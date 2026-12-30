"""All wards beside each other, small areas, and the data the website is built from (PLT-34)."""

from __future__ import annotations

import json

import duckdb
import pytest
from conftest import BUSY_WARDS, busy_city
from fastapi.testclient import TestClient
from pydantic import ValidationError

from pi_platform import cli
from pi_platform.stats.expected_range import ratio_interval
from pi_platform.web_check import DRAFT_MARKER
from serving.api.app import create_app
from serving.api.screens import WardMonthsResponse

WARD = "cct:ward:2026:061"


def test_the_interval_is_wide_for_few_reports_and_holds_the_ratio():
    few, many = ratio_interval(6, 6, 14.0, 0.99, 0.9), ratio_interval(600, 600, 665.0, 0.99, 0.9)
    assert few[0] < 1 < few[1] and many[0] < 1 < many[1]
    assert few[1] - few[0] > 5 * (many[1] - many[0])
    assert ratio_interval(0, 6, 14.0, 0.99, 0.9)[0] == 0
    # With chance alone (Poisson), 90% of a count of 100 is about 100 plus or minus 16.
    low, high = ratio_interval(100, 100, 127.4, 0.99, 0.9)
    assert (low, high) == pytest.approx((0.84, 1.17), abs=0.01)


@pytest.fixture(scope="module")
def warehouse(fixture_warehouse, tmp_path_factory):
    path = fixture_warehouse.copy(tmp_path_factory.mktemp("comparison") / "wh.duckdb")
    with duckdb.connect(str(path)) as con:
        busy_city(con)
    return path


@pytest.fixture(scope="module")
def api(warehouse):
    with TestClient(create_app(str(warehouse), preview=True)) as client:
        yield client


def test_every_ward_is_there_in_ward_order_with_its_state(api):
    data = api.get("/comparison", params={"measure_group": "supply_failure"}).json()
    assert data["period"] == {"start": "2026-06-01", "end": "2026-06-01"}  # the latest settled month
    wards = {w["place"]["place_id"][-3:]: w for w in data["wards"]}
    assert list(wards) == sorted(wards) and set(BUSY_WARDS) <= set(wards)
    assert wards["061"]["band"] == "above" and wards["061"]["low"] > 1
    assert wards["061"]["low"] < wards["061"]["ratio"]["value"] < wards["061"]["high"]
    data = api.get("/comparison", params={"measure_group": "water_quality"}).json()
    assert {w["reports"]["state"] for w in data["wards"]} == {"hidden"} or any(
        w["reports"] == {"state": "shown", "value": 0, "provisional": False} for w in data["wards"])
    quiet = data["wards"][0]
    assert quiet["ratio"]["state"] == "missing" and quiet["low"] is None and quiet["band"] is None


def test_a_provisional_month_is_marked_and_never_judged(api):
    data = api.get("/comparison", params={"measure_group": "supply_failure", "month": "2026-09-01"}).json()
    shown = [w for w in data["wards"] if w["ratio"]["state"] == "shown"]
    assert shown and all(w["ratio"]["provisional"] and w["band"] is None for w in shown)


@pytest.mark.parametrize("params", [
    {"measure_group": "nothing"}, {"measure_group": "supply_failure", "month": "1999-01-01"},
])  # fmt: skip
def test_comparison_of_something_unknown_is_404(api, params):
    assert api.get("/comparison", params=params).status_code == 404


def test_small_areas_of_one_ward(api):
    params = {"place_id": WARD, "measure_group": "supply_failure"}
    response = api.get("/areas", params=params)
    assert response.status_code == 200, response.text
    data = response.json()
    assert 0 < data["located_share"] <= 1 and data["period"]["start"][5:] in ("01-01", "07-01")
    for cell in data["cells"]:
        assert len(cell["outline"]) >= 6 and cell["outline"][0] != cell["outline"][-1]
        assert all(18 < x < 19.1 and -34.5 < y < -33.3 for x, y in cell["outline"])
    assert "ward it was filed under" in data["limitations"][-1]
    assert api.get("/areas", params={**params, "place_id": "cct:municipality:cape_town"}).status_code == 404


def test_public_mode_has_no_drafts(warehouse):
    with TestClient(create_app(str(warehouse), preview=False)) as client:
        for path, params in (("/comparison", {"measure_group": "supply_failure"}),
                             ("/areas", {"place_id": WARD, "measure_group": "supply_failure"})):
            assert client.get(path, params=params).status_code == 404


def test_web_data_saves_the_answers_and_says_what_is_missing(warehouse, tmp_path):
    draft, public = tmp_path / "draft", tmp_path / "public"
    assert cli.main(["web-data", "--preview", "--warehouse", str(warehouse), "--out", str(draft)]) == 0
    build = json.loads((draft / "build.json").read_text())
    assert build["mode"] == "preview" and build["marker"] == DRAFT_MARKER
    assert json.loads((draft / "series-061.json").read_text())["place"]["place_id"] == WARD
    assert (draft / "comparison-supply_failure.json").exists()
    # The reading views are built from one answer for each ward. A warehouse without place names has none.
    assert (draft / "search-061.json").exists() or "search-061" in build["missing"]

    assert cli.main(["web-data", "--warehouse", str(warehouse), "--out", str(public)]) == 0
    build = json.loads((public / "build.json").read_text())
    assert "marker" not in build and "published yet" in build["missing"]["series-061"]
    assert not list(public.glob("series-*.json")) and (public / "wards.json").exists()
    # A second run replaces the first. A folder that holds something else is left alone.
    assert cli.main(["web-data", "--warehouse", str(warehouse), "--out", str(public)]) == 0
    (tmp_path / "mine").mkdir()
    (tmp_path / "mine/notes.txt").write_text("keep")
    assert cli.main(["web-data", "--warehouse", str(warehouse), "--out", str(tmp_path / "mine")]) == 2
    assert (tmp_path / "mine/notes.txt").read_text() == "keep"


def test_a_build_with_drafts_cannot_be_published(tmp_path):
    (tmp_path / "index.html").write_text("<p>fine</p>")
    assert cli.main(["web-check", str(tmp_path)]) == 0
    (tmp_path / "index.html").write_text(f"<meta content='{DRAFT_MARKER}'>")
    assert cli.main(["web-check", str(tmp_path)]) == 1


def test_every_ward_in_every_month_agrees_with_the_comparison(api):
    data = api.get("/ward-months", params={"measure_group": "supply_failure"}).json()
    count = len(data["months"])
    assert 1 < count <= 36 and data["months"] == sorted(data["months"]) and data["provisional"][-1]
    assert [w["place"]["place_id"] for w in data["wards"]] == sorted(w["place"]["place_id"] for w in data["wards"])
    for month in ("2026-06-01", "2026-09-01"):
        i = data["months"].index(month)
        one = api.get("/comparison", params={"measure_group": "supply_failure", "month": month}).json()["wards"]
        for line, ward in zip(data["wards"], one, strict=True):
            assert line["place"] == ward["place"]
            assert line["reports"][i] == ward["reports"].get("value")
            assert line["ratios"][i] == ward["ratio"].get("value")
            state = ward["ratio"]["state"]
            wanted = state if state != "shown" else ward["band"] or "provisional"
            assert line["marks"][i] == ("hidden" if ward["reports"]["state"] == "hidden" else wanted)
    assert api.get("/ward-months", params={"measure_group": "nothing"}).status_code == 404
    assert len(api.get("/ward-months", params={"measure_group": "network_leak", "months": 5}).json()["months"]) == 5


def test_a_hidden_count_cannot_be_in_the_answer():
    line = {"place": {"place_id": "cct:ward:2026:001", "place_type": "ward", "name": "Ward 1"},
            "marks": ["hidden"], "reports": [3], "ratios": [None]}
    finding = {"sources": [{"source_id": "s", "title": "t", "publisher": "p", "url": "https://example.org",
                            "licence": "l", "evidence_kind": "reported"}],
               "dates": {"start": "2026-01-01", "end": "2026-01-31", "fetched": None},
               "coverage": {"place_id": None, "boundary_vintage": "2026", "note": "n"}, "definitions": ["d"],
               "limitations": ["l"], "confidence": "low", "months": ["2026-01-01"], "provisional": [False],
               "measure": {"measure_group": "g", "label": "l", "nature": "measure"}}
    with pytest.raises(ValidationError, match="shows a hidden count"):
        WardMonthsResponse(**finding, wards=[line])
