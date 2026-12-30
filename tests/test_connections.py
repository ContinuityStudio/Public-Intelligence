"""GET /connections (PLT-28), on the fixture warehouse with ward 61 covered."""

from __future__ import annotations

import json

import duckdb
import pytest
from conftest import cover_ward_61, publish_pack
from fastapi.testclient import TestClient

from pi_platform.candidates.store import add_candidate
from pi_platform.candidates.store import create_schema as create_candidates
from pi_platform.gazetteer.store import build as build_gazetteer
from serving.api.app import create_app
from serving.api.store import Store

WARD, SUBURB, WATER = "cct:ward:2026:061", "cct:suburb:5558235", "water_and_sanitation"
URL = "https://example.org/unverified-report"


@pytest.fixture(scope="module")
def world(fixture_warehouse, tmp_path_factory):
    root = tmp_path_factory.mktemp("connections")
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
            con.execute("""insert into graph.graph_edge values
                ('Source:cct_wards_2026', 'Topic:water_and_sanitation', 'REPORTS_ON', '{}', 'curated', '{}')""")
        yield path, root


@pytest.fixture(scope="module")
def api(world):
    with TestClient(create_app(str(world[0]), preview=False)) as client:
        yield client


def _get(api, status=200, **params):
    res = api.get("/connections", params=params)
    assert res.status_code == status, res.text
    return res.json()


def _nodes(body, kind):
    return {n["label"] for n in body["nodes"] if n["node_type"] == kind}


def test_place_and_topic_give_what_holds_the_finding_up(api):
    body = _get(api, place_id=WARD, topic_id=WATER)
    assert body["title"] == "What connects to water and sanitation in Ward 61"
    assert _nodes(body, "Place") == {"Ward 61", "City of Cape Town"}
    assert _nodes(body, "Topic") == {"Water and sanitation"}
    assert len(_nodes(body, "Claim")) == 3 and _nodes(body, "Indicator") == {"Water fault reports"}
    assert "City of Cape Town" in _nodes(body, "Institution") and _nodes(body, "Source")
    assert {x["link_type"] for x in body["links"]} == {
        "DERIVED_FROM", "LOCATED_IN", "MEASURES", "PUBLISHED_BY", "REPORTS_ON", "RESPONSIBLE_FOR"}
    assert body["left_out"] == 0


def test_every_link_has_evidence_and_says_what_it_does_not_show(api):
    links = _get(api, place_id=WARD, topic_id=WATER)["links"]
    for link in links:
        assert link["evidence"].get("source_ids") or link["evidence"].get("reference"), link["link_id"]
        assert link["in_words"].endswith(".") and link["does_not_show"].endswith(".") and link["why"]
        assert "{" not in link["in_words"] + link["does_not_show"]
        assert link["sources"] or not link["evidence"].get("source_ids")  # a law or a definition is not a source
        assert ".md" not in link["why"] and ".yaml" not in link["why"]
        for source in (x for x in (link["src_id"], link["dst_id"]) if x.startswith("Source:")):
            assert [s["source_id"] for s in link["sources"]] == [source.removeprefix("Source:")]
    # The world holds one link without evidence. It is never returned.
    assert "Source:cct_wards_2026|REPORTS_ON|Topic:water_and_sanitation" not in {x["link_id"] for x in links}
    duty = next(x for x in links if x["link_type"] == "RESPONSIBLE_FOR")
    assert duty["origin"] == "curated" and "Constitution" in duty["why"]


def test_a_link_says_when_its_source_was_fetched(api, world):
    with duckdb.connect(str(world[0]), read_only=True) as con:
        known = Store(con).fetched_by_source()
    links = [x for x in _get(api, place_id=WARD, topic_id=WATER)["links"] if x["link_type"] == "PUBLISHED_BY"]
    assert links and known
    for link in links:
        stamp = known.get(link["sources"][0]["source_id"])
        assert link["fetched"] == (stamp and stamp.isoformat().replace("+00:00", "Z"))


def test_one_claim(api):
    claim = api.get("/claims", params={"place_id": WARD}).json()["claims"][0]
    body = _get(api, claim_id=claim["claim_id"])
    assert _nodes(body, "Claim") == {claim["text"]} and "Ward 61" in _nodes(body, "Place")
    assert claim["limitations"][0] in body["limitations"]
    assert _get(api, 404, claim_id=999)


def test_a_suburb_uses_the_findings_of_its_ward(api):
    body = _get(api, place_id=SUBURB, topic_id=WATER)
    assert {"Kommetjie", "Ward 61"} <= _nodes(body, "Place") and len(_nodes(body, "Claim")) == 3


def test_the_limit_is_kept_and_reported(api):
    full = _get(api, place_id=WARD, topic_id=WATER)
    small = _get(api, place_id=WARD, topic_id=WATER, limit=5)
    assert len(small["nodes"]) == 5 and small["left_out"] == len(full["nodes"]) - 5 > 0
    assert {n["node_type"] for n in small["nodes"]} == {"Claim", "Place", "Topic"}  # the finding stays longest


def test_unverified_sources_have_no_links(api):
    body = _get(api, place_id=WARD, topic_id=WATER)
    assert [c["url"] for c in body["candidates"]] == [URL]
    assert URL not in json.dumps([body["nodes"], body["links"]])


def test_a_gap_is_shown_as_missing(api):
    body = _get(api, place_id="cct:ward:2026:092", topic_id=WATER)
    assert not _nodes(body, "Claim")
    gaps = [n for n in body["nodes"] if n["state"] == "missing"]
    assert gaps and not {n["node_id"] for n in gaps} & {x[k] for x in body["links"] for k in ("src_id", "dst_id")}


def test_drafts_appear_only_in_preview(world, monkeypatch):
    """The graph was built while the pack was published. Now it is a draft again."""
    monkeypatch.delenv("PI_DOMAINS_DIR")
    with TestClient(create_app(str(world[0]), preview=False)) as public:
        body = _get(public, place_id=WARD, topic_id=WATER)
        assert not _nodes(body, "Claim") and not _nodes(body, "Indicator")
        assert "logged" not in json.dumps(body)
        _get(public, 404, claim_id=4)
    with TestClient(create_app(str(world[0]), preview=True)) as preview:
        assert _nodes(_get(preview, place_id=WARD, topic_id=WATER), "Claim")


@pytest.mark.parametrize("params, status", [
    ({}, 422), ({"place_id": WARD}, 422), ({"topic_id": WATER}, 422),
    ({"claim_id": 4, "place_id": WARD, "topic_id": WATER}, 422), ({"claim_id": 4, "topic_id": WATER}, 422),
    ({"place_id": "cct:ward:2026:999", "topic_id": WATER}, 404), ({"place_id": WARD, "topic_id": "weather"}, 404),
])
def test_bad_requests(api, params, status):
    _get(api, status, **params)


def test_a_reader_can_say_that_a_link_is_wrong(api, world):
    link = _get(api, place_id=WARD, topic_id=WATER)["links"][0]["link_id"]
    res = api.post("/corrections", json={"about": "link", "ref": link, "message": "This link is wrong, see the map."})
    assert res.status_code == 202
    saved = json.loads((world[1] / "raw" / "corrections" / f"{res.json()['correction_id']}.json").read_text())
    assert (saved["about"], saved["ref"]) == ("link", link)


def test_without_a_graph_the_server_says_so(fixture_warehouse, tmp_path):
    path = fixture_warehouse.copy(tmp_path / "wh.duckdb")
    with TestClient(create_app(str(path), preview=False)) as bare:
        _get(bare, 503, place_id=WARD, topic_id=WATER)
