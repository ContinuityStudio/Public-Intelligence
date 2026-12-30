"""Complaint type to topic mapping (SEED-03)."""

from __future__ import annotations

import csv
import json
import re

import pytest
from pydantic import ValidationError

from pi_platform.config import REPO_ROOT, taxonomy_path
from pi_platform.taxonomy.schema import load_taxonomy
from pi_platform.taxonomy.service_types import UNMAPPED, TypeMap, UnknownType, load_type_map

MAP = load_type_map(REPO_ROOT / "taxonomy" / "service_request_topics.yaml")


def test_every_topic_exists():
    assert {r.topic for r in MAP.rules} - {UNMAPPED} <= set(load_taxonomy(taxonomy_path()).by_id())


def test_every_type_in_the_fixtures_and_the_profile_is_covered():
    rows = json.loads((REPO_ROOT / "tests/fixtures/arcgis/sr_rows.json").read_text())["features"]
    profile = (REPO_ROOT / "docs/research/cct-service-requests-profile.md").read_text()
    types = {r["attributes"]["C3_Complaint_Type"] for r in rows}
    types |= set(re.findall(r"`((?:WAT|WMM|SEW): [^`]+)`", profile))
    assert len(types) > 20
    for t in types:
        MAP.rule_for(t)


def test_mapping_agrees_with_the_infrastructure_seed():
    topic = {"water": "water_and_sanitation", "sanitation": "water_and_sanitation", "electricity": "electricity"}
    with (REPO_ROOT / "transform/seeds/c3_infrastructure_prefix.csv").open() as fh:
        for row in csv.DictReader(fh):
            assert MAP.rule_for(row["prefix"]).topic == topic[row["service"]], row


def test_longest_prefix_wins_and_unknown_types_fail():
    assert MAP.rule_for("Water Standpipes").topic == UNMAPPED  # a billing queue
    assert MAP.rule_for("OSL - Water").topic == "water_and_sanitation"
    assert MAP.rule_for("osl - customer care").topic == UNMAPPED
    with pytest.raises(UnknownType):
        MAP.rule_for("A brand new complaint type")


@pytest.mark.parametrize("rules", [
    [{"topic": UNMAPPED, "prefixes": ["x"]}],
    [{"topic": "a", "prefixes": ["x"]}, {"topic": "b", "prefixes": ["X"]}],
])
def test_bad_rules_are_rejected(rules):
    with pytest.raises(ValidationError):
        TypeMap(version=1, rules=rules)
