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
    ("budget for ward 61", "/ask/municipal-spending/"),
    ("water in Durban", "/outside/"),
    ("ward 10 and ward 61", "/not-understood/"),
    ("qwerty", "/not-understood/"),
    ("", "/not-understood/"),
])  # fmt: skip
def test_find_sends_the_reader_to_a_page(site, typed, page):
    response = site.get("/find", params={"q": typed})
    assert response.status_code == 303 and response.headers["location"] == page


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
