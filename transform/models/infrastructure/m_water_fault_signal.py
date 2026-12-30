"""Wards and measure groups with unusual reporting now (INF-18). The rule is `signals` in question.yaml."""

import pandas as pd
import yaml

from pi_platform.config import domains_dir
from pi_platform.stats.signals import standing_out


def model(dbt, session):
    dbt.config(materialized="table")
    expected = dbt.ref("water_fault_expected").df()
    spec = yaml.safe_load((domains_dir() / "infrastructure" / "question.yaml").read_text(encoding="utf-8"))
    expected["month"] = pd.to_datetime(expected["month"])
    return standing_out(expected, spec["signals"]["min_months"])
