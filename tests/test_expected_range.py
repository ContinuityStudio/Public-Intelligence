"""Expected range for monthly reports (INF-16), on series with a known answer."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from pi_platform.stats.expected_range import Rule, expected_table

RULE = Rule(level=0.99, window_months=24, min_history_months=24, min_expected=5)
MONTHS = pd.date_range("2023-01-01", periods=48, freq="MS")
SETTLED = 45
WAVE = 1 + 0.5 * np.cos(2 * np.pi * (MONTHS.month.to_numpy() - 7) / 12)  # most reports in July


def table(wards: dict[str, object], hidden: set[tuple[str, int]] = frozenset()) -> pd.DataFrame:
    """The public table for these wards, beside a large rest of the city that follows `city`."""
    rows = [
        (ward, month, "network_leak", None if (ward, t) in hidden else float(round(v)), (ward, t) in hidden,
         t >= SETTLED)
        for ward, series in wards.items()
        for t, (month, v) in enumerate(zip(MONTHS, np.broadcast_to(series, len(MONTHS)), strict=True)) if round(v) > 0
    ]
    return pd.DataFrame(rows, columns=["ward_2026", "month", "measure_group", "reports", "suppressed",
                                       "is_provisional"])


def run(wards, ward="001", rule=RULE, **kw) -> pd.DataFrame:
    out = expected_table(table(wards, **kw), rule, min_cell=5)
    return out[out["ward_2026"] == ward].reset_index(drop=True)


def test_flat_series_is_always_within():
    out = run({"001": 40, "002": 4000})
    assert set(out["band"][:SETTLED]) == {"within"}
    assert out["range_expected"].to_numpy() == pytest.approx(40, abs=0.5)
    assert (out["range_low"] < 40).all() and (out["range_high"] > 40).all()


def test_season_is_expected_and_a_month_against_the_season_is_not():
    seasonal = 60 * WAVE
    out = run({"001": seasonal, "002": 4000 * WAVE})
    assert set(out["band"][:SETTLED]) == {"within"}
    assert out["range_expected"].to_numpy() == pytest.approx(seasonal, rel=0.05)
    july_level_in_january = seasonal.copy()
    july_level_in_january[24] = 90
    assert run({"001": july_level_in_january, "002": 4000 * WAVE})["band"][24] == "above"


@pytest.mark.parametrize("value, band", [(120, "above"), (8, "below"), (0, "below")])
def test_only_the_odd_month_is_marked(value, band):
    series = np.full(48, 40.0)
    series[30] = value
    out = run({"001": series, "002": 4000})
    assert out["band"][30] == band
    assert out["range_expected"][30] == pytest.approx(40, abs=0.5)  # not part of its own baseline
    assert set(out["band"][:SETTLED].drop(30)) == {"within"}


def test_a_fall_in_known_wards_is_not_a_fall_in_reports():
    known = np.where(np.arange(48) < 36, 0.96, 0.6)
    city = {"001": 50 * known, "002": 4000 * known, "unknown": 4050 * (1 - known)}
    out = run(city)
    assert set(out["band"][:SETTLED]) == {"within"}
    assert out["range_expected"][40] == pytest.approx(30, abs=1)
    assert expected_table(table(city), RULE, 5)["ward_2026"].ne("unknown").all()


def test_provisional_months_get_a_range_but_no_mark():
    series = np.full(48, 40.0)
    series[SETTLED:] = 400
    out = run({"001": series, "002": 4000})[SETTLED:]
    assert out["band"].isna().all() and set(out["no_band_reason"]) == {"provisional"}
    assert out["range_expected"].to_numpy() == pytest.approx(40, abs=5)


def test_sparse_ward_gets_no_range_and_a_reason():
    out = run({"001": np.arange(48) % 3, "002": 4000})
    assert set(out["no_band_reason"]) == {"too_few_reports"}
    assert out[["range_low", "range_expected", "range_high", "band"]].isna().all(axis=None)


def test_too_little_history_gets_no_range():
    short = table({"001": 40, "002": 4000})
    short = short[short["month"] < MONTHS[24]]
    assert set(expected_table(short, RULE, 5)["no_band_reason"]) == {"not_enough_history"}


def test_a_month_that_was_not_loaded_is_left_out():
    gap = table({"001": 40, "002": 4000})
    out = expected_table(gap[gap["month"] != MONTHS[20]], RULE, 5)
    assert MONTHS[20] not in set(out["month"])
    assert set(out[~out["is_provisional"]]["band"]) == {"within"}


def test_the_result_does_not_depend_on_a_hidden_count():
    hidden = {("001", 10), ("001", 30)}
    results = []
    for value in (1, 4, 9):
        series = np.full(48, 12.0)
        series[[10, 30]] = value
        frame = table({"001": series, "002": 4000}, hidden=hidden)
        frame.loc[frame["suppressed"], "reports"] = value  # even if a caller forgets to blank it
        results.append(expected_table(frame, RULE, 5))
    pd.testing.assert_frame_equal(results[0], results[1])
    pd.testing.assert_frame_equal(results[0], results[2])
    row = results[0][(results[0]["ward_2026"] == "001") & (results[0]["month"] == MONTHS[30])].iloc[0]
    assert row["no_band_reason"] == "hidden_count" and pd.isna(row["band"]) and row["range_expected"] > 0


def test_normal_months_are_rarely_marked():
    rng = np.random.default_rng(7)
    wards = {f"{n:03}": rng.poisson(20 * WAVE) for n in range(1, 41)}
    out = expected_table(table({**wards, "900": 4000 * WAVE}), RULE, 5)
    tested = out[out["band"].notna()]
    assert len(tested) > 1500 and tested["band"].ne("within").mean() < 0.03


def test_bad_rules_are_rejected():
    with pytest.raises(ValueError):
        Rule(level=99, window_months=24, min_history_months=24, min_expected=5)
    with pytest.raises(ValueError):
        Rule(level=0.99, window_months=24, min_history_months=12, min_expected=5)
