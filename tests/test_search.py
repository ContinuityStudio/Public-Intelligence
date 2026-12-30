"""GET /search and lens parity (PLT-23), on the fixture warehouse with ward 61 covered."""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import get_args

import duckdb
import pytest
from conftest import cover_ward_61, publish_pack
from fastapi.testclient import TestClient
from pydantic import ValidationError

from ai.client import AIClient
from pi_platform.candidates.store import add_candidate
from pi_platform.candidates.store import create_schema as create_candidates
from pi_platform.cli import main
from pi_platform.coverage.store import import_requests, log_request, request_counts
from pi_platform.gazetteer.store import build as build_gazetteer
from serving.api import models as m
from serving.api.app import create_app

WARD, KOMMETJIE, WATER = "cct:ward:2026:061", "cct:suburb:5558235", "water_and_sanitation"
LENSES = get_args(m.Lens)
URL = "https://example.org/unverified-report"
QUERIES = ["water leaks in Kommetjie", "sewer in Cape Town", "power and water in Ward 61", "water in Ward 92",
           "water leak Durban North", "water leaks"]


@pytest.fixture(scope="module")
def world(fixture_warehouse, tmp_path_factory):
    """The warehouse path. PI_DOMAINS_DIR points at the published pack for the whole module."""
    root = tmp_path_factory.mktemp("search")
    path = fixture_warehouse.copy(root / "wh.duckdb")
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("PI_DOMAINS_DIR", str(publish_pack(root / "domains").parent))
        mp.setenv("PI_RAW_URL", str(root / "raw"))
        with duckdb.connect(str(path)) as con:
            cover_ward_61(con)
            build_gazetteer(con)
            create_candidates(con)
            add_candidate(con, URL, b"999 outages", "water", publisher="Unverified Daily",
                          resolved_place=WARD, resolved_topic=WATER)
            log_request(con, "water ward 92", "cct:ward:2026:092", WATER)
            log_request(con, "water ward 92 again", "cct:ward:2026:092", WATER)
        yield path


@pytest.fixture(scope="module")
def api(world):
    with TestClient(create_app(str(world), preview=False)) as client:
        yield client


def _get(api, q, **params):
    res = api.get("/search", params={"q": q, **params})
    assert res.status_code == 200, res.text
    return res.json()


# --- lens parity (03 §8) -------------------------------------------------------------


@pytest.mark.parametrize("query", QUERIES)
def test_every_lens_shows_the_same_facts(api, query):
    results = {lens: _get(api, query, lens=lens) for lens in LENSES}
    shown = [r.pop("presentation") for r in results.values()]
    first = results["citizen"]
    assert all(r == first for r in results.values())
    assert [p["lens"] for p in shown] == list(LENSES)


def test_lens_snapshot(api):
    """The ids that must not differ by lens, written out, so a change to them is a visible diff."""
    for lens in LENSES:
        got = _get(api, "water leaks in Kommetjie", lens=lens)
        assert [c["text"] for c in got["claims"]] == [
            "Ward 61 logged 0.15 informal-settlement-water reports per 1,000 residents from June 2025 to May 2026.",
            "Ward 61 logged 0.15 network-leak reports per 1,000 residents from June 2025 to May 2026.",
            "Ward 61 logged 0.13 supply-failure reports per 1,000 residents from June 2025 to May 2026.",
        ]
        assert [c["claim_id"] for c in got["claims"]] == [4, 5, 6]
        assert len(got["limitations"]) == 4 and got["conflicts"] == []


def test_a_lens_lists_every_section_and_keeps_limitations_open(api):
    everything = set(get_args(m.Section))
    for lens in LENSES:
        p = _get(api, "water in Ward 61", lens=lens)["presentation"]
        assert set(p["section_order"]) == everything and p["always_open"] == ["limitations"]
    assert api.get("/search", params={"q": "water", "lens": "mayor"}).status_code == 422


# --- the payload ---------------------------------------------------------------------


def test_claims_and_candidates_are_separate_and_required(api):
    schema = api.get("/openapi.json").json()["components"]["schemas"]["SearchResponse"]
    assert {"claims", "candidates", "limitations", "conflicts", "state"} <= set(schema["required"])
    got = _get(api, "water in Ward 61")
    assert [c["url"] for c in got["candidates"]] == [URL]
    assert got["candidates"][0]["label"] == "found, not yet verified"
    rest = json.dumps({k: v for k, v in got.items() if k != "candidates"})
    assert URL not in rest and "Unverified Daily" not in rest
    for name in ("claims", "candidates"):
        with pytest.raises(ValidationError):
            m.SearchResponse(**{k: v for k, v in got.items() if k != name})


def test_covered_result_carries_the_evidence_chain(api):
    got = _get(api, "water leaks in Kommetjie")
    assert got["state"] == "covered" and got["not_covered_yet"] is None
    assert all(c["epistemic"] == "estimated" and c["sources"] for c in got["claims"])
    assert {n["node_type"] for n in got["path"]["nodes"]} >= {"Place", "Topic", "Claim", "Source", "Indicator"}
    assert got["query"]["places"][0]["options"][0] == {
        "place_id": KOMMETJIE, "place_type": "suburb", "name": "Kommetjie"}


def test_not_covered_yet_says_why_what_is_close_and_who_else_asked(api):
    got = _get(api, "water in Ward 92")
    assert got["state"] == "not_covered" and got["claims"] == []
    gap = got["not_covered_yet"]
    assert gap["reason"] and gap["requests"] == 2
    assert any(n["place_id"] == WARD and n["covered"] for n in gap["nearest"])
    assert _get(api, "water leak Durban North")["not_covered_yet"]["reason"].startswith("Not covered yet")
    assert _get(api, "power and water in Ward 61")["state"] == "partly_covered"
    assert _get(api, "water leaks")["state"] == "needs_place"


def test_nothing_unsigned_is_shown_in_public(world, monkeypatch):
    monkeypatch.delenv("PI_DOMAINS_DIR")  # the real packs: a draft contract and unsigned gates
    with TestClient(create_app(str(world), preview=False)) as public:
        got = _get(public, "water in Ward 61")
        assert got["state"] == "not_covered" and got["claims"] == []
    with TestClient(create_app(str(world), preview=True)) as draft:
        got = _get(draft, "water in Ward 61")
        assert got["state"] == "preview" and got["claims"] and not got["coverage"][0]["covered"]


def test_query_limits_and_personal_details(api):
    assert api.get("/search", params={"q": "w"}).status_code == 422
    assert api.get("/search", params={"q": "w" * 301}).status_code == 422
    got = _get(api, "water in Kommetjie, call 082 555 0100 or a@b.org")
    assert "[number]" in got["query"]["text"] and "a@b.org" not in json.dumps(got)


def test_search_is_unavailable_without_a_gazetteer(fixture_warehouse, tmp_path):
    with TestClient(create_app(str(fixture_warehouse.copy(tmp_path / "bare.duckdb")))) as bare:
        assert bare.get("/search", params={"q": "water in Langa"}).status_code == 503


# --- the model is off by default -----------------------------------------------------


def test_the_model_runs_only_when_switched_on(world, tmp_path, monkeypatch):
    calls = []

    def create(**params):
        calls.append(params)
        text = "Residents reported sewer overflows [[c:5]]." if "claims" in str(params["messages"][0]) else json.dumps({
            "places": [{"typed": "Kometjie", "proposed": "Kommetjie"}],
            "topics": [{"typed": "sewer", "proposed": "sewer"}], "period": None, "intent": "overview"})
        return SimpleNamespace(model="m", stop_reason="end_turn", content=[SimpleNamespace(type="text", text=text)])

    ai = AIClient(client=SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(create=create))),
                  log_path=tmp_path / "log.jsonl")
    with TestClient(create_app(str(world), preview=False, ai=ai)) as client:
        got = _get(client, "sewer Kometjie")
        assert got["query"]["interpreted_by"] == "model" and got["claims"] and got["summary"] is None
        assert got["query"]["places"][0]["corrected_to"] == "Kommetjie" and len(calls) == 1
    monkeypatch.setenv("PI_SEARCH_SUMMARY", "1")
    with TestClient(create_app(str(world), preview=False, ai=ai)) as client:
        got = _get(client, "sewer Kometjie")
        assert got["summary"]["claim_ids"] == [5] and "Not reviewed" in got["summary"]["label"]


def test_default_search_uses_rules(api):
    got = _get(api, "water in Kommetjie")
    assert got["query"]["interpreted_by"] == "rules" and got["summary"] is None


# --- coverage requests ---------------------------------------------------------------


def test_a_coverage_request_is_queued_then_counted_once(api, world, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("PI_RAW_URL", str(tmp_path / "raw"))
    body = {"query": "power in Langa, I am at 12 Main Road", "topic_id": "electricity", "place_id": WARD}
    before = world.read_bytes()
    assert api.post("/coverage-requests", json=body).status_code == 202
    assert world.read_bytes() == before
    [file] = (tmp_path / "raw/coverage_requests").iterdir()
    assert "12 Main Road" not in file.read_text()

    (file.parent / "bad.json").write_text("{")
    copy = tmp_path / "copy.duckdb"
    copy.write_bytes(before)
    with duckdb.connect(str(copy)) as con:
        added, bad = import_requests(con)
        assert added == 1 and len(bad) == 1
        assert import_requests(con)[0] == 0
        assert {"place_id": WARD, "topic_id": "electricity", "requests": 1, "notify": 0} in request_counts(con)
    assert main(["coverage-requests", "--warehouse", str(copy)]) == 1
    assert "electricity" in capsys.readouterr().out


@pytest.mark.parametrize("body", [
    {"query": "x"}, {"query": "water", "place_id": "nowhere"}, {"query": "water", "topic_id": "crime"},
    {"query": "water", "email": "a@b.org"}, {},
])  # fmt: skip
def test_bad_coverage_requests_are_rejected(api, body):
    assert api.post("/coverage-requests", json=body).status_code == 422
