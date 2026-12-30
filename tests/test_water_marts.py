"""Water marts (INF-02, INF-03, INF-04, INF-07): seeds match question.yaml, values are right on fixtures."""

from __future__ import annotations

import csv
from datetime import date

import duckdb
import pytest
import yaml

from pi_platform.config import REPO_ROOT

QUESTION = yaml.safe_load((REPO_ROOT / "domains" / "infrastructure" / "question.yaml").read_text())
DBT_DIR = REPO_ROOT / "transform"


@pytest.mark.parametrize(
    ("seed_name", "key"),
    [
        ("c3_water_measure_group", "measures_groups"),
        ("c3_sanitation_measure_group", "sanitation_measures_groups"),
    ],
)
def test_measure_group_seed_matches_question_yaml(seed_name, key):
    with (DBT_DIR / "seeds" / f"{seed_name}.csv").open() as fh:
        seed = {(r["complaint_type"], r["measure_group"]) for r in csv.DictReader(fh)}
    spec = {(code, g) for g, codes in QUESTION[key].items() if isinstance(codes, list) for code in codes}
    assert seed == spec


def test_every_sanitation_group_has_a_label():
    groups = {g for g, codes in QUESTION["sanitation_measures_groups"].items() if isinstance(codes, list)}
    assert set(QUESTION["sanitation_measure_group_labels"]) == groups


def test_dbt_thresholds_match_question_yaml():
    dbt_vars = yaml.safe_load((DBT_DIR / "dbt_project.yml").read_text())["vars"]
    closed = next(m for m in QUESTION["measures"] if m["id"] == "closed_within_days")
    assert dbt_vars["settled_after_months"] == QUESTION["scope"]["settled_after_months"]
    small = next(m for m in QUESTION["measures"] if m["id"] == "small_area_reports")
    assert dbt_vars["min_located_share"] == small["min_located_share"]
    assert dbt_vars["min_completion_recorded_share"] == closed["min_completion_recorded_share"]


@pytest.fixture
def con(fixture_warehouse):
    with duckdb.connect(str(fixture_warehouse.path)) as c:
        yield c


def test_every_measure_group_is_covered_by_the_fixture(con):
    groups = {g for (g,) in con.execute("select distinct measure_group from infra.m_water_fault_reports").fetchall()}
    assert {"supply_failure", "network_leak", "informal_settlement_water"} <= groups


def test_sanitation_counts_sewer_faults_and_leaves_routine_work_out(con):
    """INF-14. The fixture has blocked sewers, and also tank emptying and a missing cover, which do not count."""
    types = dict(con.execute("""select complaint_type, count(*) from harm.harm_service_request
        where complaint_type like 'SEW%' group by 1""").fetchall())
    assert {"SEW: Blocked/Overflow", "SEW: Empty Conservancy Tank", "SEW: Missing Manhole Cover"} == set(types)
    counted = dict(con.execute("""select measure_group, sum(reports) from infra.m_sanitation_fault_reports
        group by 1""").fetchall())
    assert counted == {"sewer_fault": types["SEW: Blocked/Overflow"]}


def test_reports_without_a_ward_are_unknown_not_dropped(con):
    for mart, where in (
        ("m_water_fault_reports", "complaint_type in (select complaint_type from ref.c3_water_measure_group)"),
        ("m_reporting_intensity", """not exists (select 1 from ref.c3_infrastructure_prefix
            where starts_with(lower(complaint_type), lower(prefix)))"""),
    ):
        no_ward = con.execute(
            f"select count(*) from harm.harm_service_request where ward_2026_from_point is null and {where}"
        ).fetchone()[0]
        unknown = con.execute(
            f"select coalesce(sum(reports), 0) from infra.{mart} where ward_2026 = 'unknown'"
        ).fetchone()[0]
        assert no_ward == unknown
    assert unknown > 0  # the fixture has requests without coordinates


def test_months_are_provisional_until_three_months_after_they_end(con):
    # The newest fixture request is from 1 Sep 2026.
    rows = dict(con.execute("select distinct month, is_provisional from infra.m_water_fault_reports").fetchall())
    assert rows[date(2026, 5, 1)] is False
    assert rows[date(2026, 6, 1)] is True


def test_infrastructure_requests_do_not_count_as_general_reporting(con):
    general = con.execute("select sum(reports) from infra.m_reporting_intensity").fetchone()[0]
    by_type = dict(con.execute(
        "select complaint_type, count(*) from harm.harm_service_request group by 1"
    ).fetchall())
    infra = ("WAT", "WMM", "WINF", "SEW", "No Power", "EPIC Electricity", "Standpipe", "Tap ")
    assert general == sum(n for t, n in by_type.items() if not t.startswith(infra))


def test_completion_shares_are_null_with_a_reason_when_dates_are_missing(con):
    rows = con.execute("""select completion_recorded_share, closed_within_1_day_share, closed_within_3_days_share,
        closed_within_7_days_share, null_reason from infra.m_time_to_complete""").fetchall()
    assert any(r[4] for r in rows) and any(r[4] is None for r in rows)
    for recorded, d1, d3, d7, reason in rows:
        if recorded < 0.9:
            assert (d1, d3, d7, reason) == (None, None, None, "too_few_completion_dates")
        else:
            assert reason is None and d1 <= d3 <= d7


def test_rate_per_1000_matches_a_hand_worked_example(con):
    """INF-05: the rate is reports / residents x 1,000. An unknown ward has a null rate, not zero."""
    with (DBT_DIR / "seeds" / "geo_population.csv").open() as fh:
        people = {r["area_code"]: float(r["population"]) for r in csv.DictReader(fh) if r["area_type"] == "cct_ward"}
    known = set()
    for mart in ("m_water_fault_reports", "m_reporting_intensity"):
        rows = con.execute(f"select ward_2026, reports, per_1000, _source_ids from infra.{mart}").fetchall()
        for ward, reports, rate, sources in rows:
            known.add(ward != "unknown")
            if ward == "unknown":
                assert rate is None and "worldpop_zaf_100m_2026" not in sources
            else:
                assert rate == pytest.approx(reports * 1000 / people[ward])
                assert "worldpop_zaf_100m_2026" in sources
    assert known == {True, False}
