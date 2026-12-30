"""Intervals and change marking (INF-06). Exact values: chi-square quantiles for Poisson counts."""

from __future__ import annotations

import pytest

from pi_platform.stats.rate_change import direction, poisson_interval

RULE = {"level": 0.9, "min_reports": 30}


@pytest.mark.parametrize("count, low, high", [
    # Exact 90% Poisson limits (Garwood), from standard tables.
    (0, 0.0, 2.996),
    (5, 1.970, 10.513),
    (10, 5.425, 16.962),
    (100, 84.139, 118.079),
])
def test_interval_is_close_to_the_exact_one(count, low, high):
    got = poisson_interval(count, 0.9)
    assert got.low == pytest.approx(low, abs=0.06)
    assert got.high == pytest.approx(high, abs=0.06)


def test_direction_on_known_inputs():
    assert direction(100, 200, **RULE) == "up"
    assert direction(200, 100, **RULE) == "down"
    assert direction(100, 110, **RULE) == "no_clear_change"
    assert direction(100, 100, **RULE) == "no_clear_change"


def test_both_periods_need_enough_reports():
    assert direction(29, 200, **RULE) == "too_few_reports"
    assert direction(200, 29, **RULE) == "too_few_reports"
    assert direction(30, 200, **RULE) == "up"


def test_a_fall_that_only_reflects_missing_locations_is_not_marked():
    # Counts fall by 25%, but the share of reports with a known ward also fell from 96% to 72%.
    assert direction(400, 300, **RULE) == "down"
    assert direction(400, 300, placed_before=0.96, placed_after=0.72, **RULE) == "no_clear_change"
    # The adjustment alone cannot create a change either.
    assert direction(400, 400, placed_before=0.96, placed_after=0.6, **RULE) == "no_clear_change"


def test_bad_input_is_rejected():
    with pytest.raises(ValueError):
        poisson_interval(-1)
    with pytest.raises(ValueError):
        poisson_interval(1, 90)
    with pytest.raises(ValueError):
        direction(50, 50, placed_before=0, **RULE)
