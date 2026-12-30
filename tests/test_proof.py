"""Proof of a claim and the corrections log (PLT-29), on the fixture warehouse."""

from __future__ import annotations

import json

import duckdb
import pytest
from fastapi.testclient import TestClient

from pi_platform.claims.observations import build as build_claims
from pi_platform.claims.store import get_claims
from pi_platform.registry.loader import load_registry
from serving.api.app import create_app

WARD = "cct:ward:2026:061"
STEPS = ["received", "distinct_requests", "water_faults", "with_known_ward", "counted"]


@pytest.fixture(scope="module")
def world(fixture_warehouse, tmp_path_factory):
    """Claims are built, one number changes, and the claims are built again."""
    path = fixture_warehouse.copy(tmp_path_factory.mktemp("proof") / "wh.duckdb")
    ids = list(load_registry())
    with duckdb.connect(str(path)) as con:
        build_claims(con, "infrastructure", "first", ids)
        con.execute("""update pub.water_fault_trend set reports_after = 40, per_1000_after = 0.99
            where ward_2026 = '061' and measure_group = 'network_leak'""")
        assert build_claims(con, "infrastructure", "second", ids)["corrected"] == 1
        old, new = next((c["supersedes"], c["claim_id"]) for c in get_claims(con) if c["supersedes"])
    return path, old, new


@pytest.fixture(scope="module")
def api(world):
    with TestClient(create_app(str(world[0]), preview=True)) as client:
        yield client


def _get(api, url, status=200):
    res = api.get(url)
    assert res.status_code == status, res.text
    return res.json()


def test_one_claim_or_404(api, world):
    _, old, new = world
    assert _get(api, f"/claims/{new}")["claim_id"] == new
    assert _get(api, "/claims/999999", 404)
    assert _get(api, f"/claims/{old}", 404)["detail"] == f"claim {old} was corrected; see claim {new}"
    _get(api, f"/claims/{old}/proof", 404)


def test_proof_goes_from_the_figure_to_the_records(api, world):
    body = _get(api, f"/claims/{world[2]}/proof")
    kinds = [p["part"] for p in body["parts"]]
    assert kinds[0] == "figure" and body["parts"][0]["title"] == body["claim"]["text"]
    assert kinds.index("measure") < kinds.index("records") < kinds.index("missing")
    assert "water_fault_trend.v1" in next(p["note"] for p in body["parts"] if p["part"] == "measure")
    [row] = body["rows"]
    assert (row["ward_2026"], row["measure_group"], row["per_1000_after"]) == ("061", "network_leak", 0.99)
    assert not any(k.startswith("_") for k in row)
    assert body["review"] == "not_reviewed" and "Review by a person" in {p["title"] for p in body["parts"]}
    assert body["method_url"].endswith("/domains/infrastructure/methods.md")
    assert body["claim"]["confidence"] and body["claim"]["epistemic"] == "estimated"


def test_steps_come_from_the_pipeline_and_only_go_down(api, world):
    body = _get(api, f"/claims/{world[2]}/proof")
    assert [x["step"] for x in body["steps"]] == STEPS
    values = [x["records"]["value"] for x in body["steps"]]
    assert values == sorted(values, reverse=True) and values[-1] == 40
    assert body["steps_period"] == {"start": body["claim"]["dates"]["start"], "end": body["claim"]["dates"]["end"]}
    with duckdb.connect(str(world[0]), read_only=True) as con:
        wanted = con.execute("select sum(water_faults) from pub.water_fault_steps where month between ? and ?",
                             list(body["steps_period"].values())).fetchone()[0]
    assert values[2] == wanted > 0


def test_steps_match_the_tables_they_describe(fixture_warehouse):
    with duckdb.connect(str(fixture_warehouse.path)) as con:
        total = con.execute("""select sum(distinct_requests), sum(water_faults), sum(with_known_ward),
            bool_and(received >= distinct_requests) from infra.m_water_fault_step""").fetchone()
        assert total == (*con.execute("""select (select count(*) from harm.harm_service_request), count(*),
            count(*) filter (ward_2026 <> 'unknown') from infra.int_water_fault_report""").fetchone(), True)
        off = con.execute("""select max(abs(p.water_faults - m.water_faults)), max(p.water_faults % 10)
            from pub.water_fault_steps p join infra.m_water_fault_step m using (month)""").fetchone()
        assert off[0] <= 5 and off[1] == 0


def test_every_version_has_its_reason(api, world):
    _, old, new = world
    versions = _get(api, f"/claims/{new}/proof")["versions"]
    assert [v["claim_id"] for v in versions] == [new, old]
    assert [v["release"] for v in versions] == ["second", "first"]
    assert versions[0]["reason"].startswith("Calculated again from newer records: rate from 0.")
    assert versions[1]["reason"] is None


def test_corrections_log(api, world):
    body = _get(api, "/corrections")
    [entry] = body["corrections"]
    assert body["total"] == 1 and entry["claim_id"] == world[2]
    assert "0.99" in entry["now"] and "0.99" not in entry["was"] and entry["reason"]
    assert _get(api, "/corrections?offset=1") == {"total": 1, "corrections": []}


def test_a_row_that_moved_on_is_missing_not_replaced(world, tmp_path):
    path = tmp_path / "wh.duckdb"
    path.write_bytes(world[0].read_bytes())
    with duckdb.connect(str(path)) as con:
        con.execute("""update pub.water_fault_trend set after_from = after_from + interval 1 month,
            after_to = after_to + interval 1 month""")
    with TestClient(create_app(str(path), preview=True)) as api:
        body = _get(api, f"/claims/{world[2]}/proof")
    assert body["rows"] == [] and "counted" not in {x["step"] for x in body["steps"]}
    assert "Published row" in {p["title"] for p in body["parts"] if p["part"] == "missing"}


def test_no_small_count_and_no_request_in_any_proof(api):
    for claim in _get(api, "/claims")["claims"]:
        body = _get(api, f"/claims/{claim['claim_id']}/proof")
        for row in body["rows"]:
            assert all(v is None or v == 0 or v >= 5 for k, v in row.items() if k.startswith("reports"))
        text = json.dumps([body["rows"], body["steps"], body["parts"]]).lower()
        assert not any(w in text for w in ("latitude", "longitude", "notification", "raw_path"))


def test_drafts_have_no_proof_in_public(world):
    with TestClient(create_app(str(world[0]), preview=False)) as public:
        for url in (f"/claims/{world[2]}", f"/claims/{world[2]}/proof", f"/claims/{world[1]}"):
            assert "corrected" not in json.dumps(_get(public, url, 404))
        assert _get(public, "/corrections") == {"total": 0, "corrections": []}


def test_a_measure_that_is_not_published_is_named_as_missing(fixture_warehouse, ready, tmp_path):
    """The pack is published, but only one of its contracts."""
    claim = get_claims(ready)[0]["claim_id"]
    path = ready.execute("select path from duckdb_databases() where path is not null").fetchone()[0]
    ready.close()
    with TestClient(create_app(path, preview=False)) as public:
        body = _get(public, f"/claims/{claim}/proof")
    assert body["rows"] == [] and {x["records"]["state"] for x in body["steps"]} == {"missing"}
    assert "Water fault trend" in {p["title"] for p in body["parts"] if p["part"] == "missing"}


def _figure(api, group="network_leak", place=WARD, status=200):
    return _get(api, f"/series/proof?place_id={place}&measure_group={group}", status)


def test_a_monthly_figure_has_the_same_proof_as_a_claim(api):
    body = _figure(api)
    assert [x["step"] for x in body["steps"]] == STEPS
    kinds = [p["part"] for p in body["parts"]]
    assert kinds == sorted(kinds, key=["figure", "measure", "records", "missing"].index) and "missing" in kinds
    assert body["review"] == "not_reviewed" and body["epistemic"] == "estimated" and body["sources"]
    line = next(x for x in _get(api, f"/series?place_id={WARD}")["series"]
                if x["measure"]["measure_group"] == "network_leak")
    assert [(r["month"], r["reports"], r["ratio"]) for r in body["rows"]] == [
        (p["month"], p["reports"], p["ratio"]) for p in line["months"]]


def test_the_total_of_a_year_with_a_hidden_month_is_hidden(api):
    """With a total, a reader could work out the hidden month."""
    seen = set()
    for group in ("supply_failure", "network_leak", "water_quality", "informal_settlement_water"):
        body = _figure(api, group)
        year = [r["reports"] for r in body["rows"]
                if body["steps_period"]["start"] <= r["month"] <= body["steps_period"]["end"]]
        total = body["steps"][-1]["records"]
        hidden = any(r["state"] == "hidden" for r in year)
        seen.add(hidden)
        assert total["state"] == ("hidden" if hidden else "shown")
        if not hidden:
            assert total["value"] == sum(r["value"] for r in year)
    assert True in seen


def test_a_figure_that_does_not_exist_has_no_proof(api, world):
    _figure(api, "electricity", status=404)
    _figure(api, place="cct:municipality:cape_town", status=404)
    with TestClient(create_app(str(world[0]), preview=False)) as public:
        _figure(public, status=404)
