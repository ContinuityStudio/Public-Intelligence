"""Public tables hide small counts, and the trend is right on the fixtures (INF-06, INF-08)."""

from __future__ import annotations

import duckdb
import pytest
import yaml

from pi_platform.config import REPO_ROOT
from pi_platform.privacy.suppression import min_cell_for

WINDOWS = """select distinct before_from, before_to, after_from, after_to from pub.water_fault_trend"""


@pytest.fixture
def con(fixture_warehouse):
    with duckdb.connect(str(fixture_warehouse.path)) as c:
        yield c


def test_dbt_min_cell_matches_question_yaml():
    dbt_vars = yaml.safe_load((REPO_ROOT / "transform" / "dbt_project.yml").read_text())["vars"]
    assert dbt_vars["min_cell"] == min_cell_for("infrastructure")


def test_no_public_count_is_between_1_and_4(con):
    columns = con.execute("""select table_name, column_name from information_schema.columns
        where table_schema = 'pub' and column_name like 'reports%'""").fetchall()
    assert {t for t, _ in columns} == {"water_fault_reports", "water_fault_trend", "reporting_intensity",
                                       "water_fault_small_areas", "sanitation_fault_reports"}
    for table, column in columns:
        bad = con.execute(f"select count(*) from pub.{table} where {column} > 0 and {column} < 5").fetchone()[0]
        assert bad == 0, (table, column)


def test_every_internal_row_stays_visible_in_public(con):
    for public, internal in (
        ("water_fault_reports", "m_water_fault_reports"),
        ("sanitation_fault_reports", "m_sanitation_fault_reports"), ("reporting_intensity", "m_reporting_intensity"),
        ("time_to_complete", "m_time_to_complete"), ("water_fault_trend", "m_water_fault_trend"),
    ):
        n = [con.execute(f"select count(*) from {t}").fetchone()[0] for t in (f"pub.{public}", f"infra.{internal}")]
        assert n[0] == n[1] > 0


def test_nothing_derived_from_a_hidden_count_is_shown(con):
    for table, columns in {
        "water_fault_reports": ["reports", "per_1000", "repeat_share"],
        "sanitation_fault_reports": ["reports", "per_1000", "repeat_share"],
        "reporting_intensity": ["reports", "per_1000"],
        "time_to_complete": ["closed_within_1_day_share", "closed_within_3_days_share", "closed_within_7_days_share"],
        "water_fault_trend": ["change_pct"],
    }.items():
        shown = " or ".join(f"{c} is not null" for c in columns)
        assert con.execute(f"select count(*) from pub.{table} where suppressed and ({shown})").fetchone()[0] == 0
    assert con.execute("""select count(*) from pub.water_fault_trend
        where (reports_before is null and per_1000_before_high is not null)
           or (reports_after is null and per_1000_after_high is not null)""").fetchone()[0] == 0


def test_a_period_total_does_not_give_a_hidden_month_away(con):
    """Total minus the visible months must leave at least two hidden months that add up to 5 or more."""
    windows = con.execute(WINDOWS).fetchall()
    assert len(windows) == 1
    before_from, before_to, after_from, after_to = windows[0]
    checked = 0
    for start, end, column in ((before_from, before_to, "reports_before"), (after_from, after_to, "reports_after")):
        rows = con.execute(f"""
            select t.{column} - coalesce(sum(p.reports), 0), count(*) filter (p.suppressed)
            from pub.water_fault_trend t join pub.water_fault_reports p using (ward_2026, measure_group)
            where p.month between ? and ? and t.{column} is not null
            group by ward_2026, measure_group, t.{column}""", [start, end]).fetchall()
        for left, hidden in rows:
            checked += 1
            assert (left, hidden) == (0, 0) or (left >= 5 and hidden >= 2)
    assert checked


def test_trend_periods_are_settled_and_a_year_each(con):
    before_from, before_to, after_from, after_to = con.execute(WINDOWS).fetchone()
    assert (before_from.isoformat(), before_to.isoformat()) == ("2024-06-01", "2025-05-01")
    assert (after_from.isoformat(), after_to.isoformat()) == ("2025-06-01", "2026-05-01")
    # The fixture has few reports per ward, so nothing may be called a change.
    assert con.execute("select distinct direction from pub.water_fault_trend").fetchall() == [("too_few_reports",)]


def test_trend_adds_up_to_the_monthly_counts(con):
    total = con.execute("select sum(reports_before + reports_after) from infra.m_water_fault_trend").fetchone()[0]
    monthly = con.execute("""select sum(reports) from infra.m_water_fault_reports
        where ward_2026 <> 'unknown' and month between '2024-06-01' and '2026-05-01'""").fetchone()[0]
    assert total == monthly > 0


def test_expected_range_covers_every_ward_month_and_marks_nothing_in_sparse_wards(con):
    """The fixture has few reports per ward, so it shows the reasons and no range."""
    rows = con.execute("""select count(*), count(range_expected), count(band), bool_and(no_band_reason is not null)
        from pub.water_fault_expected""").fetchone()
    assert rows[0] > 0 and rows[1:] == (0, 0, True)
    missing = con.execute("""select count(*) from pub.water_fault_reports r
        anti join pub.water_fault_expected e using (ward_2026, month, measure_group)
        where r.ward_2026 <> 'unknown'""").fetchone()[0]
    assert missing == 0
