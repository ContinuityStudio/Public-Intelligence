"""Source discovery (AI-05): the fetch rules, what is stored, and the eval gate."""

from __future__ import annotations

import json
from types import SimpleNamespace

import duckdb
import httpx
import pytest

from ai.client import AIClient
from ai.discovery.discover import discover, requested_gaps
from ai.discovery.fetch import NotFetched, PoliteFetcher, load_allowlist
from ai.evals.search import discovery as evals
from ai.query.interpret import interpret
from pi_platform import cli
from pi_platform.candidates import store
from pi_platform.coverage.store import check_all, log_request
from pi_platform.gazetteer.store import build as build_gazetteer
from pi_platform.registry.loader import load_registry

HOST = "https://www.capetown.gov.za"
TYPED = "electricity in Ward 61 call me on 0821234567"


class Clock:
    def __init__(self):
        self.now, self.waits = 0.0, []

    def sleep(self, seconds):
        self.waits.append(seconds)
        self.now += seconds


def fetcher(pages, robots="User-agent: *\nDisallow: /private/", clock=None):
    """`pages` maps an address to a response. Every request that would leave is kept in `sent`."""
    sent, clock = [], clock or Clock()

    def answer(request):
        sent.append(str(request.url))
        if request.url.path == "/robots.txt":
            return robots if isinstance(robots, httpx.Response) else httpx.Response(200, text=robots)
        found = pages.get(str(request.url), httpx.Response(404))
        if isinstance(found, Exception):
            raise found
        return found

    client = httpx.Client(transport=httpx.MockTransport(answer))
    return PoliteFetcher(load_allowlist(), client, sleep=clock.sleep, clock=lambda: clock.now), sent


# --- fetch rules ----------------------------------------------------------------------------


@pytest.mark.parametrize("url", [
    "https://example.org/", "http://www.capetown.gov.za/", "https://capetown.gov.za.example.org/",
    "https://evilcapetown.gov.za.co/", "https://www.capetown.gov.za:8443/", "https://user:pw@www.capetown.gov.za/",
    "https://www.capetown.gov.za@example.org/", "file:///etc/passwd", "https://127.0.0.1/", "https://www.capetown.gov.za:x/",
])
def test_nothing_off_the_allowlist_is_asked(url):
    f, sent = fetcher({})
    with pytest.raises(NotFetched, match="allowlist"):
        f.get(url)
    assert sent == []


def test_a_redirect_off_the_allowlist_is_not_followed():
    f, sent = fetcher({f"{HOST}/a": httpx.Response(302, headers={"location": "https://example.org/b"})})
    with pytest.raises(NotFetched, match="allowlist"):
        f.get(f"{HOST}/a")
    assert not any("example.org" in url for url in sent)


def test_a_redirect_inside_the_allowlist_obeys_robots():
    f, sent = fetcher({f"{HOST}/a": httpx.Response(302, headers={"location": "/private/b"})})
    with pytest.raises(NotFetched, match="robots"):
        f.get(f"{HOST}/a")
    assert sent == [f"{HOST}/robots.txt", f"{HOST}/a"]


@pytest.mark.parametrize("robots", [
    httpx.Response(500), httpx.Response(403), httpx.Response(200, html="<p>Log in</p>"),
    httpx.Response(302, headers={"location": "https://example.org/robots.txt"}),
])
def test_an_unreadable_robots_file_means_no(robots):
    f, sent = fetcher({f"{HOST}/a": httpx.Response(200, text="x")}, robots)
    with pytest.raises(NotFetched):
        f.get(f"{HOST}/a")
    assert sent == [f"{HOST}/robots.txt"]


def test_a_site_without_a_robots_file_sets_no_rules():
    f, _ = fetcher({f"{HOST}/a": httpx.Response(200, text="x")}, httpx.Response(404))
    assert f.get(f"{HOST}/a").content == b"x"


def test_pause_between_requests_and_the_crawl_delay_of_the_site():
    pages = {f"{HOST}/{p}": httpx.Response(200, text=p) for p in "ab"}
    for robots, pause in (("User-agent: *", 2), ("User-agent: *\nCrawl-delay: 60", 60)):
        clock = Clock()
        f, _ = fetcher(pages, robots, clock)
        f.get(f"{HOST}/a")
        f.get(f"{HOST}/b")
        assert clock.waits == [pause, pause]
    f, sent = fetcher(pages, "User-agent: *\nCrawl-delay: 3600")
    with pytest.raises(NotFetched, match="3600 seconds"):
        f.get(f"{HOST}/a")
    assert len(sent) == 1


def test_at_most_five_requests_for_each_search_and_no_page_twice():
    f, sent = fetcher({f"{HOST}/{i}": httpx.Response(200, text="x") for i in range(9)})
    for i in (0, 0, 1, 2, 3):
        f.get(f"{HOST}/{i}")
    with pytest.raises(NotFetched, match="5 requests"):
        f.get(f"{HOST}/4")
    assert len(sent) == 5  # robots.txt counts too
    f.new_search()
    f.get(f"{HOST}/4")
    assert len(sent) == 6


def test_too_large_or_broken_pages_are_refused():
    big = httpx.Response(200, content=b"x" * 5_000_001)
    f, _ = fetcher({f"{HOST}/big": big, f"{HOST}/down": httpx.ConnectTimeout("slow")})
    for path, message in (("big", "larger"), ("down", "ConnectTimeout")):
        with pytest.raises(NotFetched, match=message):
            f.get(f"{HOST}/{path}")


# --- what is stored ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def ready(fixture_warehouse, tmp_path_factory):
    path = fixture_warehouse.copy(tmp_path_factory.mktemp("discovery") / "wh.duckdb")
    with duckdb.connect(str(path)) as con:
        build_gazetteer(con)
    return path


@pytest.fixture
def world(ready, zones):
    zones["warehouse"].write_bytes(ready.read_bytes())
    with duckdb.connect(str(zones["warehouse"])) as con:
        store.create_schema(con)
        yield con


def dataset(key, title, **more):
    return {"id": key, "properties": {"title": title, "tags": [], "licenseInfo": None, "url": None, **more}}


def portal(*datasets, term="electricity"):
    allowlist = load_allowlist()
    return {allowlist.catalogues[0].search.format(term=term): httpx.Response(200, json={"features": datasets})}


def test_a_gap_gives_candidates_with_snapshot_query_and_no_personal_details(world):
    known = load_registry()["cct_service_requests"]
    f, sent = fetcher(portal(
        dataset("a1", "Electricity <b>faults</b> 999", licenseInfo="<a href='https://x.org/terms'>Terms</a>"),
        dataset("a2", "Bus routes"), dataset("a3", "Prepaid use", tags=["electricity"]),
        dataset(known.item_id, "Electricity requests"),
        dataset("a4", "Electricity layer", url=known.endpoint.rsplit("/", 1)[0]), dataset("../x", "Electricity"),
    ))
    report = discover(world, interpret(world, TYPED), f)
    found = [store.get_candidate(world, i) for i in report.candidates]
    assert [c["title"] for c in found] == ["Electricity faults 999", "Prepaid use"]
    assert found[0]["url"].endswith("/datasets/a1") and found[0]["licence"] == "https://x.org/terms"
    with open(found[0]["snapshot_path"], encoding="utf-8") as fh:
        assert json.load(fh)["id"] == "a1"
    queries = world.execute(
        "select query_text, resolved_place, resolved_topic from candidates.candidate_query").fetchall()
    assert all("0821234567" not in q and place is None and topic == "electricity" for q, place, topic in queries)
    assert not any("0821234567" in url or "61" in url for url in sent)  # the portal sees a topic word only
    assert "status 404" in " ".join(report.skipped)  # the second word had no usable answer


def test_the_same_source_again_is_counted_not_copied(world):
    f, sent = fetcher(portal(dataset("a1", "Electricity faults")))
    first = discover(world, interpret(world, "electricity in Ward 61"), f).candidates
    requests = len(sent)
    assert discover(world, interpret(world, "electricity in Ward 92"), f).candidates == first
    assert len(sent) == requests and store.get_candidate(world, first[0])["request_count"] == 2


def test_nothing_is_fetched_when_a_query_is_covered_or_not_resolved(world, monkeypatch):
    f, sent = fetcher({})
    covered = [r.__class__(**{**r.__dict__, "missing": []}) for r in check_all(world)]
    monkeypatch.setattr("ai.agent.assemble.check_all", lambda _: covered)
    for text in ("electricity in Ward 61", "electricity in Durban", "hello"):
        assert discover(world, interpret(world, text), f).candidates == []
    assert sent == []


def test_web_search_sends_names_only_and_we_fetch_under_our_own_rules(world, tmp_path):
    hits = [SimpleNamespace(url=u, title="A page") for u in
            (f"{HOST}/ok", "https://example.org/x", f"{HOST}/private/y", f"{HOST}/ok")]
    asked = {}

    def create(**params):
        asked.update(params)
        return SimpleNamespace(model="m", stop_reason="end_turn", content=[
            SimpleNamespace(type="text", text="Ward 61 had 999 outages"),
            SimpleNamespace(type="web_search_tool_result", content=SimpleNamespace(error_code="unavailable")),
            SimpleNamespace(type="web_search_tool_result", content=hits)])

    ai = AIClient(client=SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(create=create))),
                  log_path=tmp_path / "ai.jsonl")
    f, sent = fetcher({f"{HOST}/ok": httpx.Response(200, html="<p>Notice</p>")})
    report = discover(world, interpret(world, TYPED), f, ai=ai)
    [c] = [store.get_candidate(world, i) for i in report.candidates]
    assert (c["url"], c["title"]) == (f"{HOST}/ok", "A page")
    assert not any("example.org" in u or "private" in u for u in sent) and len(report.skipped) == 4
    assert "0821234567" not in json.dumps(asked["messages"])
    assert asked["tools"][0]["allowed_domains"] == [d.domain for d in f.allowlist.domains]


def test_most_asked_gaps_become_searches_without_typed_text(world):
    log_request(world, "my secret words", "cct:ward:2026:061", "electricity")
    log_request(world, "my secret words", None, "electricity")
    log_request(world, "my secret words", "cct:ward:2026:061", "electricity")
    assert requested_gaps(world, 5) == ["Electricity in Ward 61", "Electricity in Cape Town"]
    assert interpret(world, "Electricity in Cape Town").status == "resolved"


def test_command_line(world, zones, monkeypatch, capsys):
    f, _ = fetcher(portal(dataset("a1", "Electricity faults")))
    world.close()
    monkeypatch.setattr("ai.discovery.fetch.PoliteFetcher", lambda *_: f)
    assert cli.main(["candidates", "find", "electricity in Ward 61"]) == 0
    assert "1 candidate(s) stored" in capsys.readouterr().out


# --- eval ---------------------------------------------------------------------------------------


def test_eval_gate(ready, capsys):
    report = evals.score(str(ready))
    assert report.off_allowlist == [] and report.without_snapshot_or_query == 0 and report.unlabelled == []
    assert report.queries >= 50 and report.acceptance >= 0.7


def test_eval_fails_when_the_allowlist_is_not_obeyed(ready, monkeypatch):
    monkeypatch.setattr(PoliteFetcher, "_rules", lambda *_: SimpleNamespace(can_fetch=lambda *_: True))
    real = evals.load_allowlist()

    class Open(type(real)):
        def allows(self, url):
            return True

    monkeypatch.setattr(PoliteFetcher, "__post_init__", lambda self, old=PoliteFetcher.__post_init__: (
        old(self), setattr(self, "allowlist", Open(**real.model_dump())))[0])
    assert evals.score(str(ready)).off_allowlist
