"""GET /sources and GET /methods: the registry and the topic packs, for their pages on the website (PLT-42)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from pi_platform.registry.licences import load_licences
from pi_platform.registry.loader import load_registry
from serving.api.app import create_app


@pytest.fixture(scope="module")
def api(fixture_warehouse, tmp_path_factory):
    path = fixture_warehouse.copy(tmp_path_factory.mktemp("about_api") / "wh.duckdb")
    with TestClient(create_app(str(path), preview=False)) as client:
        yield client


def test_every_source_of_the_registry_with_its_licence(api):
    found = {s["source_id"]: s for s in api.get("/sources").json()["sources"]}
    registry, licences = load_registry(), load_licences()
    assert set(found) == set(registry)
    for key, spec in registry.items():
        assert (found[key]["title"], found[key]["licence"]) == (spec.title, spec.licence)
        assert found[key]["licence_status"] == licences[spec.licence].status
        assert found[key]["fields"] == list(spec.staging.columns)
    assert found["cct_wards_2026"]["fetched"]
    assert found["cct_service_requests"]["personal_data"] == "indirect"


def test_a_licence_that_nobody_reviewed_is_not_called_allowed(api, monkeypatch):
    monkeypatch.setattr("serving.api.about.load_licences", dict)
    assert {s["licence_status"] for s in api.get("/sources").json()["sources"]} == {"not_reviewed"}


def test_a_method_has_no_reviewer_until_its_gate_passes(api, monkeypatch):
    [method] = api.get("/methods").json()["methods"]
    assert method["pack"] == "infrastructure" and method["reviewed_by"] is None and method["sources"]
    pack = {"version": "1", "updated": "2026-12-30", "status": "draft"}
    for status, expected in (("pending", None), ("pass", "A. Reviewer")):
        gates = {"method": {"status": status, "domain_reviewer": "A. Reviewer"}}
        monkeypatch.setattr("serving.api.about.question", lambda _, g=gates: {**pack, "gates": g})
        assert api.get("/methods").json()["methods"][0]["reviewed_by"] == expected
