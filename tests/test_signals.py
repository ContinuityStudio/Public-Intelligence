"""What stands out now, and one ward month by month (INF-18)."""

from __future__ import annotations

import json

import duckdb
import pandas as pd
import pytest
from conftest import busy_city
from fastapi.testclient import TestClient

from pi_platform.stats.signals import standing_out
from serving.api.app import create_app

WARD = "cct:ward:2026:061"


def _expected(bands: dict[str, list[str | None]], provisional: int = 1) -> pd.DataFrame:
    """One ward per entry, one month per band. The last `provisional` months are not settled."""
    rows = []
    for ward, series in bands.items():
        for i, (month, band) in enumerate(zip(pd.date_range("2026-01-01", periods=len(series), freq="MS"), series,
                                              strict=True)):
            rows.append((ward, "network_leak", month, band, i >= len(series) - provisional))
    return pd.DataFrame(rows, columns=["ward_2026", "measure_group", "month", "band", "is_provisional"])


def test_only_a_run_that_reaches_the_latest_settled_month_counts():
    out = standing_out(_expected({
        "005": ["within", "above", "above", "above", None],
        "004": ["within", "within", "below", "below", None],
        "003": ["above", "above", "above", "within", None],   # it is over
        "002": ["within", "within", "within", "above", None],  # one month is not enough
        "001": ["within", "above", "below", "above", None],   # not on the same side
        "006": ["above", "above", None, "above", None],       # a hidden month ends the run
    }), 2)
    assert list(out[["ward_2026", "band", "months"]].itertuples(index=False, name=None)) == [
        ("004", "below", 2), ("005", "above", 3)]
    assert str(out["since"][1].date()) == "2026-02-01" and str(out["until"][1].date()) == "2026-04-01"


def test_provisional_months_and_gaps_never_count():
    assert standing_out(_expected({"001": ["within", "within", "above", "above"]}, provisional=2), 2).empty
    gap = _expected({"001": ["above", "above", "above", None]})
    assert standing_out(gap[gap["month"] != "2026-02-01"], 2).empty
    assert standing_out(gap[:0], 2).empty
    with pytest.raises(ValueError):
        standing_out(gap, 0)


@pytest.fixture(scope="module")
def busy(fixture_warehouse, tmp_path_factory):
    path = fixture_warehouse.copy(tmp_path_factory.mktemp("busy") / "wh.duckdb")
    with duckdb.connect(str(path)) as con:
        busy_city(con)
    return path


@pytest.fixture(scope="module")
def api(busy):
    with TestClient(create_app(str(busy), preview=True)) as client:
        yield client


def _get(api, url, status=200, **params):
    res = api.get(url, params=params)
    assert res.status_code == status, res.text
    return res.json()


def test_rises_and_falls_are_listed_in_ward_order(api):
    body = _get(api, "/signals")
    assert [(x["place"]["name"], x["measure"]["measure_group"], x["direction"]) for x in body["signals"]] == [
        ("Ward 61", "supply_failure", "above"), ("Ward 92", "network_leak", "below")]
    assert body["note"] is None and "not a ranking" in body["rule"] and len(body["limitations"]) == 4
    assert body["sources"] and [x["in_words"] for x in body["signals"]] == [
        "More reports than expected since May 2026", "Fewer reports than expected since May 2026"]


def test_an_item_has_its_series_status_period_and_link_and_no_score(api):
    item = _get(api, "/signals")["signals"][0]
    assert set(item) == {"place", "measure", "direction", "since", "in_words", "epistemic", "period", "points", "query"}
    assert item["epistemic"] == "estimated" and item["period"]["end"] == "2026-06-01"
    assert all(p["state"] == "shown" and not p["provisional"] for p in item["points"])
    found = _get(api, "/series", place_id=item["place"]["place_id"])["series"][0]["months"]
    assert item["points"] == [p["reports"] for p in found if p["month"] <= "2026-06-01"]
    assert item["query"] == "water in Ward 61"


def test_words_never_claim_an_outage_or_a_cause(api):
    text = json.dumps([x["in_words"] for x in _get(api, "/signals")["signals"]]).lower()
    assert not any(w in text for w in ("outage", "because", "caused", "worst", "rank"))


def test_nothing_stands_out(fixture_warehouse, tmp_path):
    path = fixture_warehouse.copy(tmp_path / "wh.duckdb")
    with TestClient(create_app(str(path), preview=True)) as quiet:
        body = _get(quiet, "/signals")
    assert body["signals"] == [] and body["note"].startswith("Nothing is outside its expected range")


def test_drafts_list_nothing_in_public(busy):
    with TestClient(create_app(str(busy), preview=False)) as public:
        body = _get(public, "/signals")
        assert body["signals"] == [] and "not published" in body["note"] and body["rule"]
        _get(public, "/series", 404, place_id=WARD)


def test_series_says_what_each_month_is(api):
    body = _get(api, "/series", place_id=WARD)
    groups = {x["measure"]["measure_group"]: x["months"] for x in body["series"]}
    assert list(groups) == ["supply_failure", "network_leak", "water_quality", "informal_settlement_water"]
    assert all(len(months) == 24 for months in groups.values())
    supply = groups["supply_failure"]
    assert [p["band"] for p in supply[-5:]] == ["above", "above", None, None, None]
    assert supply[-1]["reports"]["provisional"] and supply[-1]["range"] and supply[-4]["ratio"]["value"] > 1.5
    quality = groups["water_quality"]
    states = {p["reports"]["state"] for p in quality}
    assert "hidden" in states and all(p["range"] is None and p["no_range_reason"] for p in quality)
    assert body["method_url"].endswith("methods.md") and body["confidence"] == "low"


def test_a_month_without_reports_is_zero_not_missing(api):
    leaks = {x["measure"]["measure_group"]: x["months"] for x in
             _get(api, "/series", place_id="cct:ward:2026:092")["series"]}["network_leak"]
    assert [p["reports"] for p in leaks[-5:-3]] == [{"state": "shown", "value": 0.0, "provisional": False}] * 2


def test_series_needs_one_ward(api):
    _get(api, "/series", 404, place_id="cct:suburb:5558235")
    _get(api, "/series", 404, place_id="cct:ward:2026:999")
    _get(api, "/series", 422)
