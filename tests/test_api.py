"""Read-only API (PLT-06), on the fixture warehouse."""

from __future__ import annotations

import json

import duckdb
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from pi_platform.claims.observations import build as build_claims
from pi_platform.registry.loader import load_registry
from serving.api import models as m
from serving.api.app import MAX_BODY, create_app

WARD = "cct:ward:2026:061"
WATER = "water_fault_reports.v1"
REQUIRED = {"sources", "dates", "coverage", "definitions", "limitations", "confidence"}


@pytest.fixture(scope="module")
def warehouse(fixture_warehouse, tmp_path_factory):
    path = fixture_warehouse.copy(tmp_path_factory.mktemp("api") / "wh.duckdb")
    with duckdb.connect(str(path)) as con:
        build_claims(con, "infrastructure", "test", list(load_registry()))
    return path


@pytest.fixture(scope="module")
def api(warehouse):
    with TestClient(create_app(str(warehouse), preview=True)) as client:
        yield client


def test_drafts_are_hidden_unless_previewed(warehouse):
    with TestClient(create_app(str(warehouse), preview=False)) as public:
        assert public.get("/indicators").json() == []
        assert public.get(f"/indicators/{WATER}").status_code == 404
        assert public.get("/claims").json() == {"total": 0, "claims": []}


def test_indicator_carries_every_required_field(api):
    body = api.get(f"/indicators/{WATER}", params={"place_id": WARD}).json()
    assert REQUIRED <= set(body) and all(body[f] for f in REQUIRED)
    assert body["status"] == "draft" and body["dates"]["fetched"]
    assert {s["source_id"] for s in body["sources"]} >= {"cct_service_requests", "worldpop_zaf_100m_2026"}
    assert body["total"] == len(body["rows"]) and {r["ward_2026"] for r in body["rows"]} == {"061"}
    assert set(body["columns"]) == set(body["rows"][0])
    assert not any(k.startswith("_") for k in body["rows"][0])
    assert all(r["reports"] is None or r["reports"] >= 5 or r["reports"] == 0 for r in body["rows"])


def test_every_public_table_is_served_with_its_nature(api):
    natures = {c["contract"]: c["nature"] for c in api.get("/indicators").json()}
    assert natures == {WATER: "measure", "water_fault_trend.v1": "measure", "reporting_intensity.v1": "proxy",
                       "time_to_complete.v1": "experimental", "water_fault_expected.v1": "measure",
                       "water_fault_small_areas.v1": "measure", "water_fault_steps.v1": "measure",
                       "water_fault_signals.v1": "measure", "sanitation_fault_reports.v1": "measure",
                       "water_fault_checks.v1": "experimental"}
    assert api.get("/indicators/water_fault_steps.v1", params={"place_id": WARD}).status_code == 404  # whole city
    for empty in ("water_fault_signals.v1", "water_fault_checks.v1"):  # nothing stands out in the sparse fixture
        assert api.get(f"/indicators/{empty}").status_code == 404
        del natures[empty]
    for contract, nature in natures.items():
        # Steps cover the whole city. The fixture has no sanitation report in this ward.
        where = {} if contract in ("water_fault_steps.v1", "sanitation_fault_reports.v1") else {"place_id": WARD}
        body = api.get(f"/indicators/{contract}", params=where).json()
        assert REQUIRED <= set(body) and all(body[f] for f in REQUIRED), contract
        assert body["rows"] and body["status"] == "draft" and body["nature"] == nature
        if nature != "measure":
            assert body["definitions"][0].lower().startswith(nature)
    trend = "/indicators/water_fault_trend.v1"
    assert api.get(trend, params={"start": "2026-01-01"}).json()["total"] > 0
    assert api.get(trend, params={"start": "2027-01-01"}).status_code == 404


def test_a_ward_gets_every_small_area_that_touches_it(api):
    rows = api.get("/indicators/water_fault_small_areas.v1", params={"place_id": WARD}).json()["rows"]
    assert rows and all("061" in r["wards_2026"].split(",") for r in rows)


def test_indicator_filters_and_pages(api):
    everything = api.get(f"/indicators/{WATER}").json()
    page = api.get(f"/indicators/{WATER}", params={"limit": 2, "offset": 1}).json()
    assert page["rows"] == everything["rows"][1:3] and page["total"] == everything["total"]
    late = api.get(f"/indicators/{WATER}", params={"start": "2026-06-01"}).json()
    assert late["dates"]["start"] >= "2026-06-01" and late["confidence"] == "low"
    assert api.get(f"/indicators/{WATER}", params={"limit": 0}).status_code == 422
    assert api.get(f"/indicators/{WATER}", params={"start": "1999-01-01", "end": "1999-02-01"}).status_code == 404
    assert api.get(f"/indicators/{WATER}", params={"place_id": "x' or 1=1"}).status_code == 404


def test_every_claim_carries_every_required_field(api):
    body = api.get("/claims").json()
    assert body["total"] == len(body["claims"]) > 0
    for c in body["claims"]:
        assert REQUIRED <= set(c) and all(c[f] for f in REQUIRED)
        assert c["evidence"] and c["epistemic"] == "estimated"
    mine = api.get("/claims", params={"place_id": WARD}).json()["claims"]
    assert mine and {c["coverage"]["place_id"] for c in mine} == {WARD}
    assert api.get("/claims", params={"place_id": "nowhere"}).status_code == 404


def test_the_schema_requires_the_fields(api):
    schemas = api.get("/openapi.json").json()["components"]["schemas"]
    for name in ("IndicatorResponse", "ClaimOut"):
        assert REQUIRED <= set(schemas[name]["required"])
    claim = api.get("/claims").json()["claims"][0]
    for field in REQUIRED:
        with pytest.raises(ValidationError):
            m.ClaimOut(**{k: v for k, v in claim.items() if k != field})


def test_a_correction_only_reaches_the_review_queue(api, warehouse, tmp_path, monkeypatch):
    monkeypatch.setenv("PI_RAW_URL", str(tmp_path / "raw"))
    before = warehouse.read_bytes()
    res = api.post("/corrections", json={
        "about": "claim", "ref": "1", "message": "The rate looks wrong. Mail a.person@example.org or 082 555 0100."})
    assert res.status_code == 202 and res.json()["status"] == "queued"
    [file] = (tmp_path / "raw" / "corrections").iterdir()
    saved = json.loads(file.read_text())
    assert saved["message"] == "The rate looks wrong. Mail [email] or [number]."
    assert saved["ref"] == "1" and warehouse.read_bytes() == before


@pytest.mark.parametrize("body, status", [
    ({"about": "claim", "message": "short"}, 422),
    ({"about": "rumour", "message": "long enough message"}, 422),
    ({"about": "other", "message": "long enough message", "email": "a@b.c"}, 422),
    ({"about": "other", "message": "x" * (MAX_BODY + 1)}, 413),
])
def test_bad_corrections_are_rejected(api, body, status):
    assert api.post("/corrections", json=body).status_code == status


def test_nothing_else_can_be_written(api):
    paths = api.get("/openapi.json").json()["paths"]
    assert {(p, method) for p, ops in paths.items() for method in ops if method != "get"} == {
        ("/corrections", "post"), ("/coverage-requests", "post"), ("/ask", "post"),
        ("/report", "post")}
