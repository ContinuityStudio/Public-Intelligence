"""What could go with an unusual change? Fixed checks, each with a verdict from a threshold (INF-19).

A check compares the change in one ward and measure group with something else that could have moved at
the same time. `share` says how much of the change goes along with it: 1 means all of it, 0 none, and
below 0 that it moved the other way. Code turns the share into a verdict. No model takes part, and a
verdict never states a cause: two things that move together can still have nothing to do with each other.

Only public tables go in, so a verdict cannot give away a hidden count.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite, log

import numpy as np
import pandas as pd

from pi_platform.stats.expected_range import UNKNOWN, Rule, expected_ranges, expected_table, season

SUPPORTED, NOT_SUPPORTED, CANNOT_TELL, MISSING = "supported", "not_supported", "cannot_tell", "missing"
COLUMNS = {
    "ward_2026": "str", "measure_group": "str", "band": "str", "since": "datetime64[us]",
    "until": "datetime64[us]", "check_id": "str", "verdict": "str", "share": "float64", "change_pct": "float64",
}
CHECKS = ("general_reporting", "citywide", "one_small_area", "repeats", "location_recording")


@dataclass(frozen=True)
class Thresholds:
    supported_at: float
    not_supported_at: float
    min_change: int  # reports; a smaller change cannot be split up

    def __post_init__(self) -> None:
        if not 0 < self.not_supported_at < self.supported_at <= 1:
            raise ValueError("need 0 < not_supported_at < supported_at <= 1")

    def verdict(self, share: float | None) -> str:
        if share is None or not isfinite(share):
            return CANNOT_TELL
        if share >= self.supported_at:
            return SUPPORTED
        return NOT_SUPPORTED if share <= self.not_supported_at else CANNOT_TELL


@dataclass(frozen=True)
class Found:
    share: float | None = None
    change_pct: float | None = None  # how far the compared thing was from its usual level


def ratio(counted: float, expected: float) -> float:
    """Half a report is added to both, so that a month without reports still has a ratio."""
    return (counted + 0.5) / (expected + 0.5)


def along_with(subject: float, other: float) -> Found:
    """How much of the change in `subject` goes along with the change in `other`, both as ratios to normal."""
    return Found(None if subject == 1 else log(other) / log(subject), 100 * (other - 1))


def _count(frame: pd.DataFrame, hidden_as: float) -> pd.Series:
    return frame["reports"].astype("float64").where(~frame["suppressed"].astype(bool), hidden_as)


def _general(others: pd.DataFrame, ward: str, months: pd.DatetimeIndex, subject: float) -> Found:
    part = others[(others["ward_2026"] == ward) & others["month"].isin(months)]
    if len(part) < len(months) or part["range_expected"].isna().any():
        return Found()
    return along_with(subject, ratio(part["count"].sum(), part["range_expected"].sum()))


def _city(reports: pd.DataFrame, ward: str, group: str, months: pd.DatetimeIndex, rule: Rule, subject: float) -> Found:
    """The rest of the city. With the ward itself in it, a ward would partly be compared with itself."""
    part = reports[(reports["measure_group"] == group) & (reports["ward_2026"] != ward)].groupby("month").agg(
        n=("count", "sum"), provisional=("is_provisional", "any"))
    part = part.reindex(pd.date_range(part.index.min(), part.index.max(), freq="MS"))
    settled = (~part["provisional"].eq(True) & part["n"].notna()).to_numpy()
    totals = part["n"].fillna(0).to_numpy(dtype=float)
    seasons = season(totals, part.index.month.to_numpy(), settled)
    found = expected_ranges(totals, settled, np.ones(len(totals)), seasons, rule, 0)
    at = part.index.get_indexer(months)
    if (at < 0).any() or any(found[i].expected is None for i in at):
        return Found()
    return along_with(subject, ratio(totals[at].sum(), sum(found[i].expected for i in at)))


def _one_area(areas: pd.DataFrame, ward: str, group: str, months: pd.DatetimeIndex, rise: bool, least: int) -> Found:
    """The half-years that hold these months, against the same half-years one year before."""
    part = areas[(areas["measure_group"] == group) & areas["wards_2026"].str.split(",").map(lambda w: ward in w)]
    starts = {pd.Timestamp(m.year, 1 if m.month <= 6 else 7, 1) for m in months}
    before = {s - pd.DateOffset(years=1) for s in starts}
    if not (starts | before) <= set(areas["period_start"]):
        return Found()
    now = part[part["period_start"].isin(starts)].groupby("h3_r8")["count"].sum()
    then = part[part["period_start"].isin(before)].groupby("h3_r8")["count"].sum()
    change = now.sub(then, fill_value=0) * (1 if rise else -1)
    if change.sum() < least:
        return Found()
    return Found(float(change.max() / change.sum()))


def _repeats(ward_months: pd.DataFrame, months: pd.DatetimeIndex, expected: float, rise: bool, least: int) -> Found:
    """Reports with the same place, day and kind as another one, against their usual share."""
    known = ward_months[ward_months["repeat_share"].notna() & ~ward_months["is_provisional"].astype(bool)]
    inside = known["month"].isin(months)
    now, usual = known[inside], known[~inside]
    counted = ward_months.loc[ward_months["month"].isin(months), "count"].sum()
    if usual["count"].sum() == 0 or (counted - expected) * (1 if rise else -1) < least:
        return Found()
    usual_share = float((usual["repeat_share"] * usual["count"]).sum() / usual["count"].sum())
    extra = float((now["repeat_share"] * now["count"]).sum()) - usual_share * expected
    return Found(extra / (counted - expected),
                 100 * (float((now["repeat_share"] * now["count"]).sum()) / counted - usual_share) if counted else None)


def _location(reports: pd.DataFrame, group: str, months: pd.DatetimeIndex, subject: float) -> Found:
    """The expected range already allows for this, so the count is compared as if it did not."""
    part = reports[(reports["measure_group"] == group) & ~reports["is_provisional"].astype(bool)]
    placed, total = (f.groupby(f["month"].isin(months))["count"].sum() for f in
                     (part[part["ward_2026"] != UNKNOWN], part))
    if not {True, False} <= set(total.index) or min(placed.get(True, 0), placed.get(False, 0)) == 0:
        return Found()
    now, usual = placed[True] / total[True], placed[False] / total[False]
    moved = float(now / usual)
    return Found(along_with(subject * moved, moved).share, 100 * float(now - usual))


def explain(
    signals: pd.DataFrame, expected: pd.DataFrame, reports: pd.DataFrame, intensity: pd.DataFrame,
    areas: pd.DataFrame, rule: Rule, thresholds: Thresholds, min_cell: int, no_record: list[str],
) -> pd.DataFrame:
    """One row per signal and check. `no_record` names the checks for which we hold no data yet."""
    if signals.empty:
        return pd.DataFrame({c: pd.Series(dtype=t) for c, t in COLUMNS.items()})
    half = min_cell / 2
    reports, intensity, expected, areas = (f.copy() for f in (reports, intensity, expected, areas))
    for frame, column in ((reports, "month"), (intensity, "month"), (expected, "month"), (areas, "period_start")):
        frame[column] = pd.to_datetime(frame[column])
    for frame in (reports, intensity, areas):
        frame["count"] = _count(frame, half)
    others = expected_table(intensity.assign(measure_group="other"), rule, min_cell).merge(
        intensity[["ward_2026", "month", "count"]], how="left", on=["ward_2026", "month"]).fillna({"count": 0})

    rows = []
    for x in signals.itertuples(index=False):
        ward, group, rise = x.ward_2026, x.measure_group, x.band == "above"
        months = pd.date_range(x.since, x.until, freq="MS")
        mine = reports[(reports["ward_2026"] == ward) & (reports["measure_group"] == group)]
        usual = expected[(expected["ward_2026"] == ward) & (expected["measure_group"] == group)
                         & expected["month"].isin(months)]["range_expected"].sum()
        subject = ratio(mine.loc[mine["month"].isin(months), "count"].sum(), usual)
        found = {
            "general_reporting": _general(others, ward, months, subject),
            "citywide": _city(reports, ward, group, months, rule, subject),
            "one_small_area": _one_area(areas, ward, group, months, rise, thresholds.min_change),
            "repeats": _repeats(mine, months, usual, rise, thresholds.min_change),
            "location_recording": _location(reports, group, months, subject),
        }
        rows += [(ward, group, x.band, months[0], months[-1], name, thresholds.verdict(f.share), f.share, f.change_pct)
                 for name, f in found.items()]
        rows += [(ward, group, x.band, months[0], months[-1], name, MISSING, None, None) for name in no_record]
    return pd.DataFrame(rows, columns=list(COLUMNS)).astype(COLUMNS)
