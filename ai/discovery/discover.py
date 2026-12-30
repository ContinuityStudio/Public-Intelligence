"""Looks for records about a gap in what we cover, and stores them as candidates (02 §3 H).

Only the names of the topic and the place leave this system, never the words that a person typed. No
figure is read from what is found. A person reviews every candidate before a source is used.
"""

from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import quote, urlsplit

import duckdb

from ai.agent.assemble import assemble
from ai.client import AIClient, AIStopError
from ai.discovery.fetch import Catalogue, NotFetched, PoliteFetcher
from ai.query.schema import QueryResult
from pi_platform.candidates import store
from pi_platform.config import taxonomy_path
from pi_platform.coverage.store import CoverageResult, clean_query, request_counts
from pi_platform.gazetteer.store import PLACE_TABLE
from pi_platform.registry.loader import load_registry
from pi_platform.registry.schema import SourceSpec
from pi_platform.taxonomy.schema import load_taxonomy

# The words that a portal is asked for. A topic that is not here is asked for by its label.
TERMS = {
    "water_and_sanitation": ("water",),
    "electricity": ("electricity", "load shedding"),
    "service_requests": ("service requests", "refuse"),
    "municipal_spending": ("tender",),  # the portal gives "budget" to every list of tariffs
}
MOST = 5  # candidates for one topic in one search: a person has to review each of them
PROMPT_VERSION = "1"
EXT = {"text/html": "html", "application/json": "json", "application/pdf": "pdf", "text/csv": "csv"}


@dataclass(frozen=True)
class Found:
    url: str
    title: str
    publisher: str
    snapshot: bytes
    ext: str
    licence: str | None = None
    whole_city: bool = False


@dataclass
class Report:
    candidates: list[int] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)  # what was not fetched, and why


def plain(text: Any) -> str:
    """Text of a portal field, which may hold HTML."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", str(text or ""))).split())


def _rank(record: dict[str, Any], term: str) -> int | None:
    """0 when the title has the term, 1 when a tag has it, None for the loose matches of a portal."""
    pattern = re.compile(rf"\b{re.escape(term.removesuffix('s'))}", re.IGNORECASE)
    words = [record.get("title"), " | ".join(map(str, record.get("tags") or []))]
    return next((i for i, w in enumerate(words) if pattern.search(re.sub(r"[-_]", " ", plain(w)))), None)


def _licence(record: dict[str, Any]) -> str | None:
    raw = str(record.get("licenseInfo") or "")
    link = re.search(r"https?://[^\s'\"<>]+", raw)
    return link[0] if link else plain(raw)[:200] or None


def in_portal(portal: Catalogue, term: str, fetcher: PoliteFetcher, registry: dict[str, SourceSpec]) -> list[Found]:
    """Datasets about a term in a data portal. The portal's own record of a dataset is the snapshot."""
    page = fetcher.get(portal.search.format(term=quote(term)))
    try:
        features = json.loads(page.content)["features"] if page.status == 200 else None
        records = [(f["id"], f["properties"], f) for f in features]
    except (ValueError, KeyError, TypeError) as exc:
        raise NotFetched(f"unusable answer (status {page.status}): {page.url}") from exc
    known = {s.item_id for s in registry.values()}
    layers = [s.endpoint for s in registry.values()]
    found: list[tuple[int, Found]] = []
    for item, record, whole in records:
        service = str(record.get("url") or "").rstrip("/")
        have = item in known or (service and any(e == service or e.startswith(f"{service}/") for e in layers))
        rank = _rank(record, term)
        if not have and rank is not None and re.fullmatch(r"\w+", item):
            found.append((rank, Found(
                portal.page.format(id=item), plain(record.get("title")), portal.publisher,
                json.dumps(whole, ensure_ascii=False, sort_keys=True).encode(), "json", _licence(record), True)))
    return [f for _, f in sorted(found, key=lambda pair: pair[0])]


def on_the_web(topic: str, place: str, fetcher: PoliteFetcher, ai: AIClient, skipped: list[str]) -> list[Found]:
    """Pages that the model's web search finds on the allowed domains. We fetch each page ourselves, under
    our own rules. Nothing that the model writes is used."""
    domains = [d.domain for d in fetcher.allowlist.domains]
    result = ai.call(
        touchpoint="H", prompt_id="source_discovery", prompt_version=PROMPT_VERSION, effort="low",
        system="Search for official public records. Search once or twice, then stop. Do not summarise anything.",
        messages=[{"role": "user", "content": f"Records or datasets about {topic} in {place}, City of Cape Town."}],
        tools=[{"type": "web_search_20260318", "name": "web_search", "allowed_domains": domains, "max_uses": 2,
                "allowed_callers": ["direct"]}],
    )
    found: list[Found] = []
    for block in result.content:
        hits = getattr(block, "content", None) if getattr(block, "type", "") == "web_search_tool_result" else None
        for hit in hits if isinstance(hits, list) else []:  # an error has no list
            if any(f.url == hit.url for f in found):
                continue
            try:
                page = fetcher.get(hit.url)
            except NotFetched as exc:
                skipped.append(str(exc))
                continue
            if page.status == 200 and page.media_type in EXT:
                found.append(Found(page.url, plain(hit.title), urlsplit(page.url).hostname or "", page.content,
                                   EXT[page.media_type]))
            else:
                skipped.append(f"status {page.status}, {page.media_type or 'no type'}: {page.url}")
    return found


def requested_gaps(con: duckdb.DuckDBPyConnection, most: int) -> list[str]:
    """The topics and places that most people asked for, as searches. What they typed is not used."""
    labels = {k: t.label for k, t in load_taxonomy(taxonomy_path()).by_id().items()}
    names = dict(con.execute(f"select place_id, canonical_name from {PLACE_TABLE}").fetchall())
    asked = [r for r in request_counts(con) if r["topic_id"] in labels]
    return [f"{labels[r['topic_id']]} in {names.get(r['place_id'], 'Cape Town')}" for r in asked[:most]]


def discover(
    con: duckdb.DuckDBPyConnection, query: QueryResult, fetcher: PoliteFetcher, *, ai: AIClient | None = None,
    coverage: list[CoverageResult] | None = None, raw_root: str | None = None,
) -> Report:
    """Stores what it finds for the topics of a query that we do not cover there. `ai` adds a web search."""
    report = Report()
    evidence = assemble(con, query, coverage=coverage)
    asked = [t for t in query.topics if any(r.topic_id == t and not r.covered for r in evidence.coverage)]
    if query.status != "resolved" or not asked:
        return report
    fetcher.new_search()
    registry, labels = load_registry(), {k: t.label for k, t in load_taxonomy(taxonomy_path()).by_id().items()}
    place = query.place_ids[0] if len(query.place_ids) == 1 else None
    for topic in asked:
        found: dict[str, Found] = {}
        for portal in fetcher.allowlist.catalogues:
            for term in TERMS.get(topic, (labels[topic],)):
                try:
                    found |= {f.url: f for f in in_portal(portal, term, fetcher, registry) if f.url not in found}
                except NotFetched as exc:
                    report.skipped.append(str(exc))
        picked = list(found.values())[:MOST]
        if ai is not None:
            name = con.execute(f"select canonical_name from {PLACE_TABLE} where place_id = ?",
                               [query.place_ids[0]]).fetchone()[0]
            try:
                picked += on_the_web(labels[topic], name, fetcher, ai, report.skipped)[:MOST]
            except AIStopError as exc:
                report.skipped.append(str(exc))
        for f in picked:
            report.candidates.append(store.add_candidate(
                con, f.url, f.snapshot, clean_query(query.query), ext=f.ext, title=f.title, publisher=f.publisher,
                licence=f.licence, resolved_topic=topic, resolved_place=None if f.whole_city else place,
                raw_root=raw_root))
    return report
