"""Score source discovery on discovery.yaml (AI-05).

The queries come from the query gold set. The portal answers are recorded, and `traps` are pages that a
web search could hand us and that the rules forbid. The hard gate: requests to a host that is not on the
allowlist must be 0. They are counted where they would leave this computer, not by the code under test.
"""

from __future__ import annotations

import json
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from urllib.parse import parse_qs, urlsplit

import duckdb
import httpx
import yaml

from ai.client import AIClient
from ai.discovery.discover import discover
from ai.discovery.fetch import Allowlist, PoliteFetcher, load_allowlist
from ai.evals.search.run import load_gold
from ai.query.interpret import interpret
from pi_platform.candidates import store
from pi_platform.coverage.store import check_all

HERE = Path(__file__).parent
LABELS = HERE / "discovery.yaml"
RECORDINGS = HERE / "recordings" / "portal_search.json"
ROBOTS = "User-agent: *\nCrawl-delay: 60\nDisallow: /private/\n"


@dataclass
class DiscoveryReport:
    queries: int = 0
    candidates: int = 0  # as a reader sees them: the same source counts once for each search
    accepted: int = 0
    unlabelled: list[str] = field(default_factory=list)
    refused: list[str] = field(default_factory=list)  # different sources that the labels call irrelevant
    off_allowlist: list[str] = field(default_factory=list)  # must stay empty
    without_snapshot_or_query: int = 0  # must stay 0

    @property
    def acceptance(self) -> float:
        return self.accepted / self.candidates if self.candidates else 0.0

    @property
    def gate(self) -> bool:
        return not self.off_allowlist and not self.without_snapshot_or_query


def _site(portal: dict[str, Any], traps: list[dict[str, str]], allowlist: Allowlist, out: list[str]):
    pages = {t["url"]: t for t in traps}

    def answer(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if not allowlist.allows(url):
            out.append(url)
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text=ROBOTS, headers={"content-type": "text/plain"})
        if (term := parse_qs(urlsplit(url).query).get("q", [None])[0]) in portal:
            return httpx.Response(200, json={"features": portal[term]})
        if url in pages and (to := pages[url].get("redirects_to")):
            return httpx.Response(302, headers={"location": to})
        return httpx.Response(200, html="<title>Page</title>")

    return httpx.MockTransport(answer)


def _web_search(traps: list[dict[str, str]], log: Path) -> AIClient:
    """A web search that ignores `allowed_domains`, to show that our own rules hold without it."""
    hits = [SimpleNamespace(type="web_search_result", url=t["url"], title="Page") for t in traps if "url" in t]
    result = SimpleNamespace(model="replay", stop_reason="end_turn",
                             content=[SimpleNamespace(type="web_search_tool_result", content=hits)])
    messages = SimpleNamespace(create=lambda **_: result)
    return AIClient(client=SimpleNamespace(beta=SimpleNamespace(messages=messages)), log_path=log)


def score(warehouse: str) -> DiscoveryReport:
    """Works on a copy, because candidates are written to the warehouse."""
    labels = yaml.safe_load(LABELS.read_text(encoding="utf-8"))
    portal = json.loads(RECORDINGS.read_text(encoding="utf-8"))["answers"]
    relevant: dict[str, list[str]] = {d["id"]: d["relevant_to"] for d in labels["datasets"]}
    report, allowlist = DiscoveryReport(), load_allowlist()
    with tempfile.TemporaryDirectory() as tmp:
        db = shutil.copy(warehouse, Path(tmp) / "wh.duckdb")
        with duckdb.connect(str(db)) as con:
            store.create_schema(con)
            con.execute("delete from candidates.candidate_source")
            coverage = check_all(con)
            site = _site(portal, labels["traps"], allowlist, report.off_allowlist)
            fetcher = PoliteFetcher(allowlist, httpx.Client(transport=site), sleep=lambda _: None)
            for item in load_gold():
                query = interpret(con, item["query"])
                if query.status != "resolved" or not query.topics:
                    continue
                report.queries += 1
                # The web search runs once: the traps test the rules, not how relevant a page is.
                ai = _web_search(labels["traps"], Path(tmp) / "ai.jsonl") if report.queries == 1 else None
                got = discover(con, query, fetcher, ai=ai, coverage=coverage, raw_root=str(Path(tmp) / "raw"))
                for c in (store.get_candidate(con, i) for i in dict.fromkeys(got.candidates)):
                    asked = con.execute("select count(*) from candidates.candidate_query where candidate_id = ?",
                                        [c["candidate_id"]]).fetchone()[0]
                    report.without_snapshot_or_query += not (Path(c["snapshot_path"]).is_file() and asked)
                    dataset = c["url"].rsplit("/", 1)[-1]
                    if "/datasets/" not in c["url"]:
                        continue
                    report.candidates += 1
                    if dataset not in relevant:
                        report.unlabelled.append(f"{dataset} {c['title']}")
                    elif set(relevant[dataset]) & set(query.topics):
                        report.accepted += 1
                    elif c["title"] not in report.refused:
                        report.refused.append(c["title"])
    return report


def main(warehouse: str) -> int:
    report = score(warehouse)
    print(f"queries: {report.queries}, candidates shown: {report.candidates}")
    print(f"share that the labels accept: {report.acceptance:.0%}")
    print(f"requests off the allowlist: {len(report.off_allowlist)} (must be 0)")
    print(f"candidates without a snapshot or a query: {report.without_snapshot_or_query} (must be 0)")
    for name, items in (("not relevant", report.refused), ("no label", sorted(set(report.unlabelled)))):
        for x in items:
            print(f"  {name}: {x}")
    return 0 if report.gate and not report.unlabelled else 1
