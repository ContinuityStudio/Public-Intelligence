"""Which small areas must be hidden, and why (INF-17). The rule is in pi_platform/privacy/small_areas.py."""

import pandas as pd

from pi_platform.privacy.small_areas import hidden_cells
from pi_platform.privacy.suppression import min_cell_for


def model(dbt, session):
    dbt.config(materialized="table")
    # dbt only sees a ref() that stands on its own line.
    pieces = dbt.ref("int_small_area_piece").df()
    served = dbt.ref("int_small_area_ward").df()
    pieces = pieces.rename(columns={"h3_r8": "cell", "ward_2026": "area", "reports": "count"})
    # Cells outside every ward are not published, so they cannot hide another cell.
    pieces = pieces[pieces["cell"].isin(set(served["h3_r8"]))]
    min_cell = min_cell_for("infrastructure")
    # Wards with a very small total in one half-year, per measure group: see `protect` in the rule.
    totals = pieces.groupby(["measure_group", "period_start", "area"])["count"].sum()
    small = totals[totals < min_cell].reset_index().groupby("measure_group")["area"].agg(set).to_dict()
    rows = [
        (cell, period, group, reason)
        for (period, group), part in pieces.groupby(["period_start", "measure_group"])
        for cell, reason in hidden_cells(part, min_cell, small.get(group, ())).items()
    ]
    columns = {"h3_r8": "str", "period_start": "datetime64[us]", "measure_group": "str", "suppression": "str"}
    return pd.DataFrame(rows, columns=list(columns)).astype(columns)
