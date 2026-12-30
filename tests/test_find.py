"""How a search without JavaScript reaches a page (PLT-35)."""

from __future__ import annotations

import json

import duckdb
import pytest
from fastapi.testclient import TestClient

from pi_platform.gazetteer.store import build as build_gazetteer
from serving.api.app import create_app


@pytest.fixture
def site(fixture_warehouse, tmp_path, monkeypatch):
    """The API with place names, and a request queue in a temporary folder."""
    monkeypatch.setenv("PI_RAW_URL", str(tmp_path / "raw"))
    path = fixture_warehouse.copy(tmp_path / "wh.duckdb")
    with duckdb.connect(str(path)) as con:
        build_gazetteer(con)
    with TestClient(create_app(str(path), preview=True), follow_redirects=False) as client:
        yield client


@pytest.mark.parametrize("typed, page", [
    ("water in ward 61", "/water/ward-61/"),
    ("leaking pipe ward 61", "/water/ward-61/"),
    ("burst pipe", "/explore/"),
    ("budget for ward 61", "/ask/municipal-spending/ward-61/"),
    ("electricity", "/ask/electricity/"),
    ("electricity in ward 10 and ward 61", "/ask/electricity/"),
    ("water in Durban", "/outside/"),
    ("water in ward 61 and ward 10", "/compare/?wards=10,61"),
    ("ward 61 and Kommetjie", "/not-understood/"),
    ("qwerty", "/not-understood/"),
    ("", "/not-understood/"),
])  # fmt: skip
def test_find_sends_the_reader_to_a_page(site, typed, page):
    response = site.get("/find", params={"q": typed})
    assert response.status_code == 303 and response.headers["location"] == page


@pytest.mark.parametrize("picked, page", [
    ({"topic_id": "water_and_sanitation", "place": "Ward 61"}, "/water/ward-61/"),
    ({"topic_id": "electricity", "place": " ward 61 "}, "/ask/electricity/ward-61/"),
    ({"topic_id": "water_and_sanitation", "place": ""}, "/explore/"),
    ({"topic_id": "water_and_sanitation", "place": "Durban"}, "/outside/"),
    ({"topic_id": "nothing", "place": ""}, "/not-understood/"),
])  # fmt: skip
def test_a_picked_topic_and_place_work_like_a_search(site, picked, page):
    assert site.get("/find", params=picked).headers["location"] == page


def test_places_have_a_page_and_wards_in_order(site):
    data = site.get("/places").json()
    assert data["suburbs"] and len({s["slug"] for s in data["suburbs"]}) == len(data["suburbs"])
    for suburb in data["suburbs"]:
        ids = [w["place_id"] for w in suburb["wards"]]
        assert ids == sorted(ids)
        page = site.get("/find", params={"q": suburb["place"]["name"]}).headers["location"]
        assert page.startswith(("/suburb/", "/choose/", "/not-understood/", "/ask/", "/explore/"))
    for name in data["shared_names"]:  # never one of them by itself
        assert site.get("/find", params={"q": name["name"]}).headers["location"] == f"/choose/{name['slug']}/"


def test_the_request_form_keeps_the_topic_and_place_and_nothing_personal(site, tmp_path):
    form = "topic_id=electricity&place=Atlantis+0821234567&name=Someone"
    response = site.post("/ask", content=form, headers={"content-type": "application/x-www-form-urlencoded"})
    assert response.status_code == 303 and response.headers["location"] == "/ask/thanks/"
    (saved,) = [json.loads(p.read_text()) for p in (tmp_path / "raw").rglob("*.json")]
    assert saved["topic_id"] == "electricity" and saved["query_text"] == "Electricity in Atlantis [number]"
    assert "Someone" not in json.dumps(saved)
    assert site.post("/ask", content="topic_id=nothing").status_code == 422


def test_the_report_form_names_the_link_and_keeps_nothing_personal(site, tmp_path):
    ref = "Source:cct_wards_2026|REPORTS_ON|Topic:water_and_sanitation"
    form = {"about": "link", "ref": ref, "message": "  Wrong ward, write to me@example.org  ", "name": "Someone"}
    response = site.post("/report", data=form)
    assert response.status_code == 303 and response.headers["location"] == "/report/thanks/"
    (saved,) = [json.loads(p.read_text()) for p in (tmp_path / "raw").rglob("*.json")]
    assert (saved["about"], saved["ref"], saved["message"]) == ("link", ref, "Wrong ward, write to [email]")
    assert "Someone" not in json.dumps(saved)


@pytest.mark.parametrize("form", [
    {"about": "link", "message": "short"}, {"about": "me", "message": "long enough text"},
])  # fmt: skip
def test_a_report_that_says_nothing_is_refused(site, form):
    assert site.post("/report", data=form).status_code == 422
