"""Last 12 settled months against the 12 before, per ward and measure group (INF-06).

Thresholds come from `trend_12m` in domains/infrastructure/question.yaml. Reports with no known
ward are left out: their number follows how often the City records a location, not the taps.
"""

import pandas as pd
import yaml

from pi_platform.config import domains_dir
from pi_platform.stats.rate_change import direction, poisson_interval


def model(dbt, session):
    dbt.config(materialized="table")
    reports = dbt.ref("m_water_fault_reports").df()
    people = dbt.ref("harm_geo_population").df()
    spec = yaml.safe_load((domains_dir() / "infrastructure" / "question.yaml").read_text(encoding="utf-8"))
    rule = next(m for m in spec["measures"] if m["id"] == "trend_12m")
    level, min_reports = rule["interval_level"], rule["min_reports"]

    columns = {
        "ward_2026": "str", "measure_group": "str",
        "before_from": "datetime64[us]", "before_to": "datetime64[us]",
        "after_from": "datetime64[us]", "after_to": "datetime64[us]",
        "reports_before": "int64", "reports_after": "int64", "population": "float64",
        "per_1000_before": "float64", "per_1000_before_low": "float64", "per_1000_before_high": "float64",
        "per_1000_after": "float64", "per_1000_after_low": "float64", "per_1000_after_high": "float64",
        "change_pct": "float64", "known_ward_share_before": "float64", "known_ward_share_after": "float64",
        "direction": "str",
    }
    empty = pd.DataFrame({c: pd.Series(dtype=t) for c, t in columns.items()})
    reports["month"] = pd.to_datetime(reports["month"])
    settled = reports[~reports["is_provisional"]]
    if settled.empty:
        return empty
    last = settled["month"].max()
    after_from, before_from = last - pd.DateOffset(months=11), last - pd.DateOffset(months=23)
    if reports["month"].min() > before_from:
        return empty  # two full periods are needed

    window = settled[settled["month"] >= before_from].copy()
    window["period"] = (window["month"] >= after_from).map({True: "after", False: "before"})
    known = window[window["ward_2026"] != "unknown"]
    placed = known.groupby("period")["reports"].sum() / window.groupby("period")["reports"].sum()
    if set(placed.dropna().index) != {"before", "after"}:
        return empty
    counts = known.pivot_table(
        index=["ward_2026", "measure_group"], columns="period", values="reports", aggfunc="sum", fill_value=0
    )
    ward_people = people[people["area_type"] == "cct_ward"].set_index("area_code")["population"].to_dict()

    rows = []
    for (ward, group), row in counts.iterrows():
        before, after = int(row["before"]), int(row["after"])
        population = ward_people.get(ward)
        per = 1000 / population if population else float("nan")
        a, b = poisson_interval(before, level).scaled(per), poisson_interval(after, level).scaled(per)
        rows.append((
            ward, group, before_from, after_from - pd.DateOffset(months=1), after_from, last,
            before, after, population, before * per, a.low, a.high, after * per, b.low, b.high,
            (after - before) / before * 100 if before else None, placed["before"], placed["after"],
            direction(before, after, level=level, min_reports=min_reports,
                      placed_before=placed["before"], placed_after=placed["after"]),
        ))
    return pd.DataFrame(rows, columns=list(columns)).astype(columns)
