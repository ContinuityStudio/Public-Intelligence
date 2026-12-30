"""Which ward-month-group counts must be hidden in public tables, and why (INF-08).

Two public tables show totals over these months: the trend shows each 12-month period, and the small
areas of a ward can add up to its half-year (INF-17). So the months of one ward and group must not give
a hidden count away through either total, or through both together. If a page ever shows one more
total over these cells, for example all wards in a month, add it to the margins here.
"""

import pandas as pd

from pi_platform.privacy.suppression import min_cell_for, suppress


def model(dbt, session):
    dbt.config(materialized="table")
    cells = dbt.ref("m_water_fault_reports").df()[["ward_2026", "month", "measure_group", "reports"]]
    trend = dbt.ref("m_water_fault_trend").df()
    cells["month"] = pd.to_datetime(cells["month"])
    cells["period"] = None
    if not trend.empty:
        first = trend.iloc[0]
        for name in ("before", "after"):
            cells.loc[cells["month"].between(first[f"{name}_from"], first[f"{name}_to"]), "period"] = name
    located = dbt.ref("int_located_month").df()
    located["month"] = pd.to_datetime(located["month"])
    half = located[located["is_included"]].set_index("month")["period_start"].astype(str).to_dict()
    cells["half_year"] = cells["month"].map(half)
    min_cell = min_cell_for("infrastructure")
    parts = [
        suppress(part, "reports", margins=[["period"], ["half_year"]], min_cell=min_cell, null_is_no_total=True).frame
        for _, part in cells.groupby(["ward_2026", "measure_group"], sort=False)
    ]
    out = pd.concat(parts, ignore_index=True)
    out = out[out["suppressed"]]
    return out[["ward_2026", "month", "measure_group", "suppression"]].astype(
        {"ward_2026": "str", "measure_group": "str", "suppression": "str"}
    )
