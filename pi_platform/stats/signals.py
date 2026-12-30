"""Which wards have unusual reporting now? (INF-18)

A ward and measure group is listed when its latest settled months were all outside the expected range,
on the same side. One month is not enough: with hundreds of ward and group pairs, chance alone puts a
few of them outside the range every month. The result is in ward order and holds no score.
"""

from __future__ import annotations

import pandas as pd

COLUMNS = {
    "ward_2026": "str", "measure_group": "str", "band": "str",
    "since": "datetime64[us]", "until": "datetime64[us]", "months": "int64",
}


def standing_out(expected: pd.DataFrame, min_months: int) -> pd.DataFrame:
    """`expected` has ward_2026, measure_group, month, band and is_provisional. `band` is null when a
    month is not compared: provisional, hidden, or without a range. Such a month ends a run."""
    if min_months < 1:
        raise ValueError("min_months must be at least 1")
    settled = expected[~expected["is_provisional"].astype(bool)]
    rows = []
    if not settled.empty:
        last = settled["month"].max()
        for (ward, group), part in settled.groupby(["ward_2026", "measure_group"], sort=True):
            part = part.sort_values("month", ascending=False)
            band = part["band"].iloc[0]
            if part["month"].iloc[0] != last or band not in ("above", "below"):
                continue
            run, wanted = [], pd.Timestamp(last)
            for month, seen in zip(part["month"], part["band"], strict=True):
                if seen != band or pd.Timestamp(month) != wanted:
                    break
                run.append(month)
                wanted -= pd.DateOffset(months=1)
            if len(run) >= min_months:
                rows.append((ward, group, band, run[-1], last, len(run)))
    return pd.DataFrame(rows, columns=list(COLUMNS)).astype(COLUMNS)
