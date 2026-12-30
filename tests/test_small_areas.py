"""Small areas cannot give a hidden count away, alone or against the ward totals (INF-17)."""

from __future__ import annotations

import random

import duckdb
import numpy as np
import pandas as pd
import pytest

from pi_platform.privacy.small_areas import hidden_cells
from pi_platform.privacy.suppression import DEFAULT_MIN_CELL, suppress


def _pieces(counts: dict[tuple[str, str], int]) -> pd.DataFrame:
    return pd.DataFrame([(c, a, n) for (c, a), n in counts.items()], columns=["cell", "area", "count"])


def _attack(counts: dict[tuple[str, str], int], hidden: dict[str, str]) -> list[str]:
    """Hidden cells whose count follows from the ward totals.

    The attacker knows every ward total, every shown cell and how each shown cell splits over wards.
    A ward total below 5 is not public, so the attacker does not have that one.
    """
    unknown = [k for k in counts if k[0] in hidden]
    if not unknown:
        return []
    wards = {a for _, a in counts}
    public = [a for a in wards if sum(n for (_, w), n in counts.items() if w == a) >= DEFAULT_MIN_CELL]
    system = np.array([[1.0 if a == w else 0.0 for _, a in unknown] for w in public]).reshape(-1, len(unknown))
    rank = np.linalg.matrix_rank(system) if len(system) else 0
    return [
        cell for cell in hidden
        if np.linalg.matrix_rank(np.vstack([system, [1.0 if c == cell else 0.0 for c, _ in unknown]])) == rank
    ]


def test_one_small_cell_would_be_exposed_by_the_ward_total():
    counts = {("a", "061"): 3, ("b", "061"): 20, ("c", "061"): 9}
    assert _attack(counts, {"a": "primary"}) == ["a"]
    hidden = hidden_cells(_pieces(counts))
    assert hidden == {"a": "primary", "c": "secondary"}
    assert _attack(counts, hidden) == []


def test_two_small_cells_that_add_up_to_too_little_get_another():
    counts = {("a", "061"): 1, ("b", "061"): 2, ("c", "061"): 9, ("d", "061"): 30}
    assert set(hidden_cells(_pieces(counts))) == {"a", "b", "c"}


def test_a_cell_across_a_boundary_is_protected_in_both_wards():
    counts = {("x", "061"): 2, ("x", "062"): 1, ("a", "061"): 10, ("b", "061"): 12, ("c", "062"): 11, ("d", "062"): 13}
    hidden = hidden_cells(_pieces(counts))
    assert set(hidden) == {"x", "a", "c"} and _attack(counts, hidden) == []


def test_nothing_is_hidden_without_a_reason():
    counts = {("a", "061"): 5, ("b", "061"): 20}
    assert hidden_cells(_pieces(counts)) == {}
    # The ward total of another period is too small, so this period may not be added up either.
    assert set(hidden_cells(_pieces(counts), protect={"061"})) == {"a", "b"}


def test_no_attack_works_on_random_maps():
    rng = random.Random(20261230)
    exposed_before = 0
    for _ in range(400):
        counts: dict[tuple[str, str], int] = {}
        for cell in range(rng.randint(2, 9)):
            for ward in rng.sample(["061", "062", "063"], rng.choice([1, 1, 1, 2, 3])):
                counts[(f"c{cell}", ward)] = rng.choice([1, 2, 4, 5, 9, 30])
        totals = _pieces(counts).groupby("cell")["count"].sum()
        exposed_before += bool(_attack(counts, dict.fromkeys(totals[totals < DEFAULT_MIN_CELL].index, "primary")))
        hidden = hidden_cells(_pieces(counts))
        assert set(totals[totals < DEFAULT_MIN_CELL].index) <= set(hidden)
        assert _attack(counts, hidden) == [], counts
    assert exposed_before > 50  # the attack does work on a map without the extra protection


@pytest.mark.parametrize("bad", [
    pd.DataFrame({"cell": ["a"], "area": ["061"], "count": [0]}),
    pd.DataFrame({"cell": ["a", "a"], "area": ["061", "061"], "count": [5, 6]}),
])
def test_bad_pieces_are_rejected(bad):
    with pytest.raises(ValueError):
        hidden_cells(bad)


def test_months_are_protected_against_two_overlapping_totals():
    """The 12-month total and the half-year total together would isolate one month."""
    months = pd.DataFrame({
        "n": [3, 9, 20, 20, 8, 20], "year": ["y"] * 6, "half": [None, None, "h", "h", "h", "h"],
    })
    margins = [["year"], ["half"]]
    alone = suppress(months, "n", margins=[["year"]]).frame["suppressed"]
    assert alone.tolist() == [True, False, False, False, True, False]  # the half-year total gives both away
    both = suppress(months, "n", margins=margins, null_is_no_total=True).frame["suppressed"]
    # Months 0 and 4 are hidden for the year; the half-year then needs a second hidden month as well.
    assert both[0] and both[4] and both[2:].sum() >= 2 and both[:2].all()


# --- on the fixtures ------------------------------------------------------------------------------


@pytest.fixture
def con(fixture_warehouse):
    with duckdb.connect(str(fixture_warehouse.path)) as c:
        c.execute("load h3")
        yield c


def test_public_table_has_no_small_count_and_no_location(con):
    total, small, leaked = con.execute("""select count(*), count(*) filter (reports < 5),
        count(*) filter (suppressed and reports is not null) from pub.water_fault_small_areas""").fetchone()
    assert total > 0 and small == leaked == 0
    columns = {c for (c,) in con.execute("""select lower(column_name) from information_schema.columns
        where table_schema = 'pub'""").fetchall()}
    assert not columns & {"latitude", "longitude", "lat", "lon", "geom", "geometry", "point", "pt", "address"}
    assert con.execute("select max(h3_get_resolution(h3_r8)) from pub.water_fault_small_areas").fetchone() == (8,)


def test_only_settled_half_years_with_enough_locations_are_used(con):
    rows = con.execute("""select period_start, count(*) filter (is_included), min(located_share) filter (is_included)
        from infra.int_located_month group by 1 having count(*) filter (is_included) > 0""").fetchall()
    assert rows and all(share >= 0.85 for _, _, share in rows)
    assert {p for p, _, _ in rows} == {
        p for (p,) in con.execute("select distinct period_start from pub.water_fault_small_areas").fetchall()}
    assert con.execute("""select count(*) from infra.int_located_month l
        join infra.m_water_fault_reports r using (month)
        where l.is_included and r.is_provisional""").fetchone()[0] == 0


def test_cells_that_cross_a_boundary_say_so(con):
    rows = con.execute("select distinct wards_2026, crosses_ward_boundary from pub.water_fault_small_areas").fetchall()
    assert all(crosses == ("," in wards) for wards, crosses in rows)
    # A cell whose reports come from two wards must be labelled.
    assert con.execute("""select count(*) from (
            select h3_r8 from infra.int_small_area_piece where ward_2026 <> 'unknown'
            group by h3_r8 having count(distinct ward_2026) > 1) m join pub.water_fault_small_areas p using (h3_r8)
        where not p.crosses_ward_boundary""").fetchone()[0] == 0


def test_ward_totals_do_not_give_a_hidden_cell_away(con):
    groups: dict[tuple, dict] = {}
    for cell, ward, period, group, n in con.execute("""select h3_r8, ward_2026, period_start, measure_group, reports
            from infra.int_small_area_piece semi join infra.int_small_area_ward using (h3_r8)""").fetchall():
        groups.setdefault((period, group), {})[(cell, ward)] = n
    hidden: dict[tuple, dict] = {}
    for cell, period, group, reason in con.execute("""select h3_r8, period_start, measure_group, suppression_reason
            from pub.water_fault_small_areas where suppressed""").fetchall():
        hidden.setdefault((period, group), {})[cell] = reason
    assert hidden
    for key, counts in groups.items():
        assert _attack(counts, hidden.get(key, {})) == []
