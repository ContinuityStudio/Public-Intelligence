"""Which ward-month-group counts must be hidden in public tables, and why (INF-08).

The public trend table shows the total of each 12-month period, so the months of one ward, group
and period must not give a hidden count away. No other total is published. If a page ever shows
one more total over these cells, for example all wards in a month, add it to the margins here.
"""

import pandas as pd

from pi_platform.privacy.suppression import min_cell_for, suppress


def model(dbt, session):
    dbt.config(materialized="table")
    cells = dbt.ref("m_water_fault_reports").df()[["ward_2026", "month", "measure_group", "reports"]]
    trend = dbt.ref("m_water_fault_trend").df()
    cells["month"] = pd.to_datetime(cells["month"])
    cells["period"] = "none"
    if not trend.empty:
        first = trend.iloc[0]
        for name in ("before", "after"):
            cells.loc[cells["month"].between(first[f"{name}_from"], first[f"{name}_to"]), "period"] = name
    min_cell = min_cell_for("infrastructure")
    parts = []
    for (_, _, period), part in cells.groupby(["ward_2026", "measure_group", "period"], sort=False):
        margins = [] if period == "none" else [[]]
        parts.append(suppress(part, "reports", margins=margins, min_cell=min_cell).frame)
    out = pd.concat(parts, ignore_index=True)
    out = out[out["suppressed"]]
    return out[["ward_2026", "month", "measure_group", "suppression"]].astype(
        {"ward_2026": "str", "measure_group": "str", "suppression": "str"}
    )
