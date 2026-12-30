"""PLT-32: dated events near a finding. They have a source and a date, and never claim an effect."""

from __future__ import annotations

from datetime import date

import duckdb
import pytest
import yaml
from fastapi.testclient import TestClient
from pydantic import ValidationError

from pi_platform.events.store import Event, check_events, load_events
from serving.api.app import create_app

WYNBERG = "cct:suburb:5558217"
GOOD = {
    "id": "a-1", "start": date(2026, 1, 27), "place_id": WYNBERG, "place_name": "Wynberg",
    "topic_id": "water_and_sanitation", "kind": "planned_work", "headline": "Planned water shut-off in Wynberg",
    "publisher": "City of Cape Town", "url": "https://example.org/a", "status": "verified",
    "checked_on": date(2026, 12, 30),
}


def write(root, *events):
    (root / "pack").mkdir(exist_ok=True)
    (root / "pack" / "events.yaml").write_text(yaml.safe_dump({"events": list(events)}))
    return root


def test_the_events_in_the_repo_are_valid():
    assert check_events() == [] and load_events()


@pytest.mark.parametrize("change", [
    {"headline": "Leaks rose because of a shut-off in Wynberg"},
    {"headline": "New pipe led to fewer leaks in Wynberg"},
    {"excerpt": "The City's Water and Sanitation Directorate will"},
    {"headline": "x" * 121},
    {"url": "http://example.org/a"},
    {"end": date(2026, 1, 1)},
    {"checked_on": None},
    {"status": "candidate"},
    {"publisher": ""},
    {"start": None},
])
def test_an_event_that_breaks_a_rule_is_refused(change):
    Event.model_validate(GOOD)
    with pytest.raises(ValidationError):
        Event.model_validate({**GOOD, **change})


@pytest.fixture
def warehouse(fixture_warehouse, tmp_path):
    return str(fixture_warehouse.copy(tmp_path / "wh.duckdb"))


def test_check_finds_a_wrong_key_topic_or_repeated_id(tmp_path, warehouse):
    assert check_events(write(tmp_path, GOOD), warehouse) == []
    bad = [{**GOOD, "place_name": "Claremont"}, {**GOOD, "id": "b", "place_id": "cct:suburb:1"},
           {**GOOD, "topic_id": "weather"}]
    errors = " | ".join(check_events(write(tmp_path, *bad), warehouse))
    for part in ("used twice", "is Wynberg, not Claremont", "cct:suburb:1 is not in the gazetteer", "'weather'"):
        assert part in errors


@pytest.fixture
def api(warehouse, tmp_path, monkeypatch):
    candidate = {**GOOD, "id": "c-1", "start": date(2026, 3, 1), "status": "candidate", "kind": "news"}
    del candidate["checked_on"]
    city = {**GOOD, "id": "city", "place_id": "cct:municipality:cape_town", "place_name": "City of Cape Town",
            "start": date(2025, 6, 1), "end": date(2025, 6, 3)}
    power = {**GOOD, "id": "power", "topic_id": "electricity"}
    unknown = {**GOOD, "id": "unknown", "place_id": "cct:suburb:1"}
    events = load_events(write(tmp_path, GOOD, candidate, city, power, unknown))
    monkeypatch.setattr("serving.api.events.load_events", lambda: events)
    with TestClient(create_app(warehouse, preview=False)) as client:
        yield client


def test_events_reach_the_wards_of_their_suburb_and_candidates_stay_apart(api, fixture_warehouse):
    with duckdb.connect(str(fixture_warehouse.path)) as con:
        [parents] = con.execute(
            "select parent_ids from harm.harm_gazetteer_place where place_id = ?", [WYNBERG]).fetchone()
        wards = [w for (w,) in con.execute(
            "select place_id from harm.harm_gazetteer_place where place_type = 'ward'").fetchall()]
    found = api.get("/events", params={"place_id": WYNBERG, "topic_id": "water_and_sanitation"}).json()
    assert [e["event_id"] for e in found["events"]] == ["city", "a-1"]
    assert [e["event_id"] for e in found["candidates"]] == ["c-1"]
    assert all(e["epistemic"] == "reported" and e["url"] and e["publisher"] for e in found["events"])
    assert found["candidates"][0]["label"] == "found, not yet verified" and "epistemic" not in found["candidates"][0]
    assert "does not mean related" in found["note"]
    for ward in wards:
        ids = [e["event_id"] for e in api.get("/events", params={"place_id": ward}).json()["events"]]
        assert ids == (["city", "a-1", "power"] if ward in parents else ["city"])


def test_events_can_be_limited_to_dates(api):
    def ids(**dates):
        body = api.get("/events", params={"place_id": WYNBERG, "topic_id": "water_and_sanitation", **dates}).json()
        return [e["event_id"] for e in body["events"]]

    assert ids(start="2025-06-03", end="2025-12-31") == ["city"]
    assert ids(start="2025-06-04") == ["a-1"]
    assert api.get("/events", params={"place_id": "cct:ward:2026:999"}).status_code == 404
