from __future__ import annotations

import re
from collections import Counter
from datetime import date
from pathlib import Path

import yaml

GOLD_SET = (
    Path(__file__).parents[1]
    / "ai"
    / "evals"
    / "search"
    / "query_interpretation.yaml"
)

EXPECTED_FIELDS = {
    "query",
    "expected_places",
    "expected_topics",
    "expected_period",
    "expected_intent",
    "expected_ambiguities",
    "expected_outcome",
    "category",
}


def load_gold_set() -> dict:
    return yaml.safe_load(GOLD_SET.read_text(encoding="utf-8"))


def test_gold_set_shape_and_coverage() -> None:
    doc = load_gold_set()
    queries = doc["queries"]

    assert doc["total_queries"] == len(queries)
    assert len(queries) >= 200
    assert len({item["query"] for item in queries}) == len(queries)

    categories = Counter(item["category"] for item in queries)
    assert categories["misspelling"] >= 20
    assert categories["multilingual"] >= 20
    assert categories["out_of_area"] >= 20

    for item in queries:
        assert set(item) == EXPECTED_FIELDS
        assert isinstance(item["expected_places"], list)
        assert item["expected_places"]
        assert all(isinstance(place, str) and place for place in item["expected_places"])
        assert isinstance(item["expected_topics"], list)
        assert item["expected_topics"]
        assert isinstance(item["expected_ambiguities"], list)


def test_labels_use_closed_vocabularies() -> None:
    doc = load_gold_set()
    topics = set(doc["closed_topics"])
    intents = set(doc["closed_intents"])
    ambiguities = set(doc["closed_ambiguities"])

    assert intents == {"overview", "trend", "comparison", "money", "sources"}

    for item in doc["queries"]:
        assert set(item["expected_topics"]) <= topics
        assert item["expected_intent"] in intents
        assert set(item["expected_ambiguities"]) <= ambiguities
        assert item["expected_outcome"] in {"covered", "not_covered"}


def test_periods_are_latest_or_explicit_ranges() -> None:
    doc = load_gold_set()

    for item in doc["queries"]:
        period = item["expected_period"]
        if period == "latest":
            continue
        assert set(period) == {"start", "end"}
        start = date.fromisoformat(str(period["start"]))
        end = date.fromisoformat(str(period["end"]))
        assert start <= end

        years = re.findall(r"\b(20\d{2})\b", item["query"])
        if len(years) == 1 and str(start.year) == years[0]:
            # A query naming one bare year covers that full calendar year,
            # unless it also names a month or a quarter.
            lowered = item["query"].lower()
            months = (
                "january", "february", "march", "april", "may", "june",
                "july", "august", "september", "october", "november",
                "december", "januarie",
            )
            if not any(month in lowered for month in months) and "quarter" not in lowered:
                assert (start.month, start.day) == (1, 1)
                assert (end.month, end.day) == (12, 31)


def test_out_of_area_and_ward_places_are_kept_as_typed() -> None:
    doc = load_gold_set()

    for item in doc["queries"]:
        if item["category"] == "out_of_area":
            assert item["expected_outcome"] == "not_covered"
            assert "unresolved" not in item["expected_places"]
            for place in item["expected_places"]:
                assert place in item["query"]
        else:
            assert item["expected_outcome"] == "covered"

        if "Ward 116" in item["query"]:
            assert any("Ward 116" in place for place in item["expected_places"])
        if "ward 106" in item["query"]:
            assert any("ward 106" in place for place in item["expected_places"])


def test_standard_queries_are_varied_and_cover_each_intent() -> None:
    doc = load_gold_set()
    standard = [item for item in doc["queries"] if item["category"] == "standard"]

    intents = Counter(item["expected_intent"] for item in standard)
    for intent in ("trend", "comparison", "money", "sources"):
        assert intents[intent] >= 10

    # The old set repeated five templates over thirty suburbs. Guard against
    # any single phrasing shape dominating again by stripping place names and
    # years, then capping how often one shape may repeat.
    places = sorted(
        {place for item in standard for place in item["expected_places"]},
        key=len,
        reverse=True,
    )
    shapes = []
    for item in standard:
        shape = item["query"]
        for place in places:
            shape = shape.replace(place, "PLACE")
        shape = re.sub(r"\b20\d{2}\b", "YEAR", shape)
        shapes.append(shape)
    assert max(Counter(shapes).values()) <= 3
    assert len(set(shapes)) >= 60

    assert any(len(item["expected_places"]) > 1 for item in standard)
    assert any(
        "spans_multiple_wards" in item["expected_ambiguities"] for item in standard
    )


def test_afrikaans_sewer_pipe_spelling_is_consistent() -> None:
    doc = load_gold_set()
    queries = [item["query"] for item in doc["queries"]]

    assert not any("Roolpyp" in query for query in queries)
    rioolpyp = [item for item in doc["queries"] if "Rioolpyp" in item["query"]]
    assert rioolpyp
    for item in rioolpyp:
        assert item["expected_topics"] == ["water_and_sanitation"]
