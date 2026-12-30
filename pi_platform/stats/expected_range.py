"""How many reports would be normal for one area in one month? (INF-16)

The expected count is: usual level of the area x season x share of reports with a known area.

- Season comes from the whole city, because one ward has too few reports to show it. It is the effect
  of each calendar month on the city total, beside a straight trend.
- The known share is the share of the city's reports that could be placed in that month. When it
  falls, every ward seems to report less.
- The usual level comes from the other settled months close to the tested one. A first estimate uses
  the median, then months that are far off are left out, so one old spike does not hide a new one.

The tested month is left out of the season and of the usual level. The range is a prediction interval
on the square-root scale, where counts have an almost constant spread. The spread is taken from the
area's own months and is never smaller than chance alone (Poisson).

Pass public counts only, with hidden counts as NaN. Then a range cannot reveal a hidden count,
because it is worked out from numbers that everyone can already see.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sqrt
from statistics import NormalDist
from typing import Literal

import numpy as np
import pandas as pd

Reason = Literal["too_few_reports", "not_enough_history"]
Band = Literal["above", "within", "below"]
UNKNOWN = "unknown"
COLUMNS = {
    "ward_2026": "str", "month": "datetime64[us]", "measure_group": "str",
    "range_low": "float64", "range_expected": "float64", "range_high": "float64",
    "band": "str", "no_band_reason": "str", "is_provisional": "bool",
}
SHIFT = 3 / 8  # Anscombe's constant
MAD_TO_SD = 1.4826
FAR_OFF = 3.0  # standard deviations


@dataclass(frozen=True)
class Rule:
    level: float
    window_months: int
    min_history_months: int
    min_expected: float

    def __post_init__(self) -> None:
        if not 0 < self.level < 1:
            raise ValueError("level must be between 0 and 1")
        if self.min_history_months < 13:
            raise ValueError("season needs more than 12 months of history")


@dataclass(frozen=True)
class Expected:
    low: float | None = None
    expected: float | None = None
    high: float | None = None
    reason: Reason | None = None

    def band(self, count: float) -> Band:
        if self.low is None or self.high is None:
            raise ValueError("no range to compare with")
        return "above" if count > self.high else "below" if count < self.low else "within"


def ratio_interval(count: float, expected: float, high: float, rule_level: float, level: float) -> tuple[float, float]:
    """The interval around one area's reports / expected, from its published range.

    `high` is the top of the range at `rule_level`. The same spread, on the same square-root scale, is put
    around the count itself. So the interval is wide for an area with few or erratic reports.
    """
    normal = NormalDist()
    root = sqrt(count + SHIFT)
    half = (sqrt(high + SHIFT) - sqrt(expected + SHIFT)) * (
        normal.inv_cdf(0.5 + level / 2) / normal.inv_cdf(0.5 + rule_level / 2))
    low = max(root - half, sqrt(SHIFT)) ** 2 - SHIFT
    return max(low, 0.0) / expected, ((root + half) ** 2 - SHIFT) / expected


def season(totals: np.ndarray, calendar_month: np.ndarray, usable: np.ndarray) -> np.ndarray:
    """Row t holds the season factor of every month, worked out without month t. NaN when unknown."""
    n = len(totals)
    out = np.full((n, n), np.nan)
    time = np.arange(n) / 12
    design = np.column_stack([time - time.mean(), *[(calendar_month == c).astype(float) for c in range(1, 13)]])
    for t in range(n):
        use = usable & (totals > 0)
        use[t] = False
        seen = np.isin(calendar_month, calendar_month[use])
        if len(np.unique(calendar_month[use])) < 12 or use.sum() < 13:
            continue
        effects = np.linalg.lstsq(design[use], np.log(totals[use]), rcond=None)[0][1:]
        factor = np.exp(effects - effects.mean())[calendar_month - 1]
        out[t, seen] = factor[seen]
    return out


def _spread(counts: np.ndarray, means: np.ndarray) -> np.ndarray:
    return 2 * (np.sqrt(counts + SHIFT) - np.sqrt(means + SHIFT))


def expected_ranges(
    counts: np.ndarray, settled: np.ndarray, known_share: np.ndarray, seasons: np.ndarray, rule: Rule,
    hidden_as: float,
) -> list[Expected]:
    """One result per month. `counts` holds every month in order: 0 for no reports, NaN for a hidden count."""
    counts = np.where(np.isnan(counts), hidden_as, counts)
    n = len(counts)
    z = NormalDist().inv_cdf(0.5 + rule.level / 2)
    out = []
    for t in range(n):
        exposure = known_share * seasons[t]
        use = settled & (np.nan_to_num(exposure) > 0)
        use[t] = False
        history_months = use.sum()
        use &= np.abs(np.arange(n) - t) <= rule.window_months
        if history_months < rule.min_history_months or not np.nan_to_num(exposure[t]) > 0:
            out.append(Expected(reason="not_enough_history"))
            continue
        y, e = counts[use], exposure[use]
        if y.sum() / use.sum() < rule.min_expected:
            out.append(Expected(reason="too_few_reports"))
            continue
        off = _spread(y, np.median(y / e) * e)
        sd = max(1.0, MAD_TO_SD * float(np.median(np.abs(off - np.median(off)))))
        keep = np.abs(off) <= FAR_OFF * sd
        history = float(e[keep].sum())
        usual = float(y[keep].sum()) / history
        mean = usual * exposure[t]
        if mean < rule.min_expected:
            out.append(Expected(reason="too_few_reports"))
            continue
        # The last factor adds what we do not know about the usual level itself.
        half = z / 2 * sd * sqrt(1 + exposure[t] / history)
        root = sqrt(mean + SHIFT)
        low = max(root - half, sqrt(SHIFT)) ** 2 - SHIFT
        out.append(Expected(low=float(low), expected=float(mean), high=float((root + half) ** 2 - SHIFT)))
    return out


def expected_table(public: pd.DataFrame, rule: Rule, min_cell: int) -> pd.DataFrame:
    """The range of every ward, measure group and month, from the public table of monthly counts.

    A month without a row had no reports. A month without reports in the whole city was not loaded, so
    it is left out.
    """
    hidden_as = min_cell / 2  # the middle of 1 to min_cell - 1
    public = public.assign(month=pd.to_datetime(public["month"]),
                           count=public["reports"].astype("float64").where(~public["suppressed"]))
    rows: list[tuple] = []
    for group, part in public.groupby("measure_group", sort=True):
        months = pd.date_range(part["month"].min(), part["month"].max(), freq="MS")
        provisional = part.groupby("month")["is_provisional"].any().reindex(months, fill_value=False).to_numpy()
        grid = part.pivot(index="ward_2026", columns="month", values="count").reindex(columns=months)
        hidden = part.pivot(index="ward_2026", columns="month", values="suppressed").reindex(columns=months)
        hidden = hidden.eq(True).to_numpy()
        counts = np.where(hidden, np.nan, grid.fillna(0).to_numpy(dtype=float))
        summed = np.where(hidden, hidden_as, counts)
        totals = summed.sum(axis=0)
        wards = grid.index.to_numpy()
        with np.errstate(invalid="ignore", divide="ignore"):
            share = summed[wards != UNKNOWN].sum(axis=0) / totals
        settled = ~provisional.astype(bool) & (totals > 0)
        seasons = season(totals, months.month.to_numpy(), settled)
        for i, ward in enumerate(wards):
            if ward == UNKNOWN:
                continue
            for t, found in enumerate(expected_ranges(counts[i], settled, share, seasons, rule, hidden_as)):
                if totals[t] == 0:
                    continue
                reason = found.reason or ("provisional" if provisional[t] else "hidden_count" if hidden[i, t] else None)
                rows.append((ward, months[t], group, found.low, found.expected, found.high,
                             None if reason else found.band(counts[i, t]), reason, bool(provisional[t])))
    return pd.DataFrame(rows, columns=list(COLUMNS)).astype(COLUMNS)
