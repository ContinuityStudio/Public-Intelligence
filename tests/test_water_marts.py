"""Water marts (INF-02, INF-03, INF-04, INF-07): seeds match question.yaml, values are right on fixtures."""

from __future__ import annotations

import csv
import os
from datetime import date

import duckdb
import pytest
import yaml
from conftest import stage_fixture_sources
from dbt.cli.main import dbtRunner

from pi_platform.config import REPO_ROOT

QUESTION = yaml.safe_load((REPO_ROOT / "domains" / "infrastructure" / "question.yaml").read_text())
DBT_DIR = REPO_ROOT / "transform"


def test_measure_group_seed_matches_question_yaml():
    with (DBT_DIR / "seeds" / "c3_water_measure_group.csv").open() as fh:
        seed = {(r["complaint_type"], r["measure_group"]) for r in csv.DictReader(fh)}
    spec = {(code, g) for g, codes in QUESTION["measures_groups"].items() if isinstance(codes, list) for code in codes}
    assert seed == spec


def test_dbt_thresholds_match_question_yaml():
    dbt_vars = yaml.safe_load((DBT_DIR / "dbt_project.yml").read_text())["vars"]
    closed = next(m for m in QUESTION["measures"] if m["id"] == "closed_within_days")
    assert dbt_vars["settled_after_months"] == QUESTION["scope"]["settled_after_months"]
    assert dbt_vars["min_completion_recorded_share"] == closed["min_completion_recorded_share"]


@pytest.fixture(scope="module")
def con(tmp_path_factory):
    """Fixture warehouse, built once for this file. dbt runs its own data tests in the same build."""
    root = tmp_path_factory.mktemp("water")
    env = {"PI_RAW_URL": root / "raw", "PI_LAKE_DIR": root / "lake", "PI_WAREHOUSE": root / "wh.duckdb"}
    with pytest.MonkeyPatch.context() as mp:
        for key, value in env.items():
            mp.setenv(key, str(value))
        stage_fixture_sources()
        mp.chdir(DBT_DIR)
        os.environ["PI_GIT_SHA"] = "test"
        res = dbtRunner().invoke(["build", "--profiles-dir", ".", "--target-path", str(root / "target")])
        assert res.success, res.exception
    with duckdb.connect(str(root / "wh.duckdb")) as c:
        yield c


def test_every_measure_group_is_covered_by_the_fixture(con):
    groups = {g for (g,) in con.execute("select distinct measure_group from infra.m_water_fault_reports").fetchall()}
    assert {"supply_failure", "network_leak", "informal_settlement_water"} <= groups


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
