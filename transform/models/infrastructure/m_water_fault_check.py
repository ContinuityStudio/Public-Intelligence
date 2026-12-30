"""Fixed checks for every ward that stands out (INF-19). Rules: `explanations` in question.yaml.

It reads public tables only, so a verdict cannot give away a hidden count.
"""

import yaml

from pi_platform.config import domains_dir
from pi_platform.privacy.suppression import min_cell_for
from pi_platform.stats.expected_range import Rule
from pi_platform.stats.explain import Thresholds, explain


def model(dbt, session):
    dbt.config(materialized="table")
    signals = dbt.ref("water_fault_signals").df()
    expected = dbt.ref("water_fault_expected").df()
    reports = dbt.ref("water_fault_reports").df()
    intensity = dbt.ref("reporting_intensity").df()
    areas = dbt.ref("water_fault_small_areas").df()
    spec = yaml.safe_load((domains_dir() / "infrastructure" / "question.yaml").read_text(encoding="utf-8"))
    rule = next(m for m in spec["measures"] if m["id"] == "expected_range")
    checks = spec["explanations"]
    return explain(
        signals, expected, reports, intensity, areas,
        Rule(rule["interval_level"], rule["window_months"], rule["min_history_months"], rule["min_expected"]),
        Thresholds(**checks["thresholds"]), min_cell_for("infrastructure"),
        [c["id"] for c in checks["checks"] if "needed" in c],
    )
