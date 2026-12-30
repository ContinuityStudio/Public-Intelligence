"""GET /coverage, topic requests and the rate limit (PLT-31)."""

from __future__ import annotations

import json

import duckdb
import pytest
from conftest import cover_ward_61, publish_pack
from fastapi.testclient import TestClient

from pi_platform.coverage.store import log_request
from pi_platform.gazetteer.store import build as build_gazetteer
from serving.api.app import create_app
from serving.api.limits import RateLimit

WARD, OTHER, WATER = "cct:ward:2026:061", "cct:ward:2026:092", "water_and_sanitation"
TYPED = "why is my tap dry in ward 92"


@pytest.fixture(scope="module")
def world(fixture_warehouse, tmp_path_factory):
    root = tmp_path_factory.mktemp("coverage_api")
    path = fixture_warehouse.copy(root / "wh.duckdb")
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("PI_DOMAINS_DIR", str(publish_pack(root / "domains").parent))
        mp.setenv("PI_RAW_URL", str(root / "raw"))
        with duckdb.connect(str(path)) as con:
            cover_ward_61(con)
            build_gazetteer(con)
            log_request(con, TYPED, OTHER, WATER)
            log_request(con, "water", OTHER, WATER)
            log_request(con, "electricity", None, "electricity")
        yield path, root


@pytest.fixture
def api(world):
    with TestClient(create_app(str(world[0]), preview=False)) as client:
        yield client


def _get(api, status=200, **params):
    res = api.get("/coverage", params=params)
    assert res.status_code == status, res.text
    return res.json()


def test_summary_per_topic(api):
    body = _get(api)
    topics = {t["topic"]["topic_id"]: t for t in body["topics"]}
    assert body["rows"] == [] and [t["topic"]["label"] for t in body["topics"]] == sorted(
        t["topic"]["label"] for t in body["topics"])
    water = topics[WATER]
    assert 0 < water["covered_places"] < water["places"] and water["missing"] and water["requests"] == 2
    assert topics["electricity"]["covered_places"] == 0 and topics["electricity"]["requests"] == 1
    assert topics["electricity"]["missing"] == ["no published ward-level indicator"]


def test_one_place_and_topic_gives_the_reasons(api):
    body = _get(api, place_id=OTHER, topic_id=WATER)
    [row], [topic] = body["rows"], body["topics"]
    assert not row["covered"] and row["missing"] == topic["missing"] and row["place"] == "Ward 92"
    assert (topic["places"], topic["covered_places"], topic["requests"]) == (1, 0, 2)
    covered = _get(api, place_id=WARD, topic_id=WATER)
    assert covered["rows"][0]["covered"] and covered["rows"][0]["missing"] == []
    assert len(_get(api, place_id=WARD)["rows"]) == len(_get(api)["topics"])


def test_unknown_place_or_topic(api):
    _get(api, 404, place_id="cct:ward:2026:999")
    _get(api, 404, topic_id="weather")


def test_typed_text_is_never_published(api):
    for params in ({}, {"place_id": OTHER}, {"topic_id": WATER}):
        assert "tap dry" not in json.dumps(_get(api, **params))


def test_requests_are_limited_per_sender_and_the_address_is_not_written(api, world):
    sent = [api.post("/coverage-requests", json={"query": "water in ward 92", "place_id": OTHER}) for _ in range(11)]
    assert [r.status_code for r in sent] == [202] * 10 + [429]
    assert 0 < int(sent[-1].headers["retry-after"]) <= 601
    assert api.post("/corrections", json={"about": "other", "message": "This is not right."}).status_code == 429
    assert _get(api)  # reading is not limited
    files = list((world[1] / "raw").rglob("*.json"))
    assert len(files) == 10 and not any("testclient" in f.read_text() for f in files)


def test_the_limit_forgets_senders():
    now = [0.0]
    limit = RateLimit(per_sender=2, overall=3, seconds=60, clock=lambda: now[0])
    assert [limit.allow("203.0.113.9") for _ in range(3)] == [0, 0, 61]
    assert limit.allow("203.0.113.10") == 0
    assert limit.allow("203.0.113.11") == 61  # the overall limit
    assert "203.0.113" not in repr(vars(limit))
    before = set(limit._counts)
    now[0] = 60
    assert limit.allow("203.0.113.9") == 0
    assert not before & set(limit._counts)  # the same sender has another code now
