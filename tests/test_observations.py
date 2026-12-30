"""Observation claims come from allowed templates only (INF-10)."""

from __future__ import annotations

import duckdb
import pytest

from pi_platform import cli
from pi_platform.claims.observations import build, load_rules, new_claim
from pi_platform.claims.store import ClaimError, check_store, get_claims
from pi_platform.registry.loader import load_registry

RULES = load_rules("infrastructure")
IDS = list(load_registry())
ROW = {
    "values": {"ward": "10", "rate": 1.5, "group": "network-leak", "start": "June 2025", "end": "May 2026"},
    "keys": {"ward_2026": "010", "measure_group": "network_leak"},
    "period": {"start": "2025-06-01", "end": "2026-05-31"},
    "source_ids": ["cct_service_requests"], "raw_paths": [], "run_id": "r",
}


@pytest.fixture
def con(fixture_warehouse, tmp_path):
    with duckdb.connect(str(fixture_warehouse.copy(tmp_path / "wh.duckdb"))) as c:
        yield c


def test_a_statement_outside_claims_allowed_is_rejected():
    with pytest.raises(ClaimError, match="not in claims_allowed"):
        new_claim("infrastructure", "t", RULES, "Ward {ward} had {rate} outages.", ROW)


def test_code_never_creates_an_association():
    association = next(t for t in RULES.templates if t.level == "association")
    with pytest.raises(ClaimError, match="only creates observations"):
        new_claim("infrastructure", "t", RULES, association.statement, ROW)


def test_claims_from_the_fixtures(con):
    done = build(con, "infrastructure", "test", IDS)
    claims = get_claims(con)
    shown = con.execute("select count(*) from pub.water_fault_trend where per_1000_after is not null").fetchone()[0]
    assert done == {"added": shown, "corrected": 0, "kept": 0} and shown > 0
    allowed = {t.statement for t in RULES.templates}
    for c in claims:
        assert c["level"] == "observation" and c["statement"] in allowed
        assert c["epistemic"] == "estimated"  # the population is modelled
        assert c["limitations"] == RULES.limitations
        [e] = c["evidence"]
        assert e["mart_table"] == "pub.water_fault_trend" and e["transform_run_id"] and e["raw_paths"]
        where = " and ".join(f"{k} = ?" for k in e["mart_row_keys"])
        rate = con.execute(f"select per_1000_after from {e['mart_table']} where {where}",
                           list(e["mart_row_keys"].values())).fetchall()
        assert len(rate) == 1 and round(rate[0][0], 2) == c["values"]["rate"]
    assert check_store(con, IDS) == []


def test_running_again_keeps_or_corrects_but_never_repeats(con):
    n = build(con, "infrastructure", "a", IDS)["added"]
    assert build(con, "infrastructure", "b", IDS) == {"added": 0, "corrected": 0, "kept": n}
    con.execute("""update pub.water_fault_trend set per_1000_after = per_1000_after + 1
        where ward_2026 = (select min(ward_2026) from pub.water_fault_trend where per_1000_after is not null)""")
    again = build(con, "infrastructure", "c", IDS)
    assert again["corrected"] >= 1 and again["added"] == 0
    assert len(get_claims(con)) == n
    assert len(get_claims(con, include_superseded=True)) == n + again["corrected"]


def test_a_marked_change_becomes_a_reported_claim(con):
    con.execute("""update pub.water_fault_trend set direction = 'down', change_pct = -41.6
        where ward_2026 = '061' and measure_group = 'informal_settlement_water'""")
    build(con, "infrastructure", "t", IDS)
    [c] = [c for c in get_claims(con) if "change" in c["values"]]
    assert c["text"] == (
        "Informal-settlement-water reports in ward 61 fell by 42% from the year before, in the 12 months to May 2026."
    )
    assert c["epistemic"] == "reported" and c["geography"] == {"place_id": "cct:ward:2026:061"}


def test_internal_tables_cannot_feed_a_claim(con):
    rules = RULES.model_copy(deep=True)
    rules.templates[0].table = "infra.m_water_fault_trend"
    with pytest.raises(ClaimError, match="public tables"):
        build(con, "infrastructure", "t", IDS, rules)


def test_cli(fixture_warehouse, tmp_path, capsys):
    path = fixture_warehouse.copy(tmp_path / "wh.duckdb")
    assert cli.main(["claims", "build", "infrastructure", "--release", "t", "--warehouse", str(path)]) == 0
    assert "added" in capsys.readouterr().out
