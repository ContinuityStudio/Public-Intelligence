"""Expected range of reports per ward, month and measure group (INF-16).

The method is in pi_platform/stats/expected_range.py and its numbers in `expected_range` in
domains/infrastructure/question.yaml. This model reads the public counts on purpose: a range that is
worked out from hidden counts could give them away.
"""

import yaml

from pi_platform.config import domains_dir
from pi_platform.privacy.suppression import min_cell_for
from pi_platform.stats.expected_range import Rule, expected_table


def model(dbt, session):
    dbt.config(materialized="table")
    public = dbt.ref("water_fault_reports").df()
    spec = yaml.safe_load((domains_dir() / "infrastructure" / "question.yaml").read_text(encoding="utf-8"))
    rule = next(m for m in spec["measures"] if m["id"] == "expected_range")
    return expected_table(
        public,
        Rule(level=rule["interval_level"], window_months=rule["window_months"],
             min_history_months=rule["min_history_months"], min_expected=rule["min_expected"]),
        min_cell_for("infrastructure"),
    )
