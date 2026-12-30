from __future__ import annotations

import copy
import time

import pytest

from pi_platform.cli import main
from pi_platform.connectors.arcgis_rest import ArcGISRestConnector
from pi_platform.pipeline import fetch_source
from pi_platform.registry.loader import get_source
from pi_platform.storage.raw import list_manifests
from pi_platform.validation.fields import SchemaChanged, check_fields

SR = "schema_jan2023_iso/FeatureServer/0"


def _conn(fake):
    return ArcGISRestConnector(client=fake.client(), backoff_s=0)


def _rename_field(fake, old: str, new: str) -> None:
    layer, rows = fake.layers[SR]
    for f in layer["fields"]:
        if f["name"] == old:
            f["name"] = new
    for feat in rows["features"]:
        feat["attributes"][new] = feat["attributes"].pop(old)


def _add_field(fake, name: str) -> None:
    layer, rows = fake.layers[SR]
    layer["fields"].append({"name": name, "type": "esriFieldTypeString", "alias": name})
    for feat in rows["features"]:
        feat["attributes"][name] = None


def test_renamed_mapped_field_fails_the_run_and_writes_nothing(zones, fake_arcgis):
    first = fetch_source("cct_service_requests", connector=_conn(fake_arcgis))
    time.sleep(1.1)  # fetch_ts has 1-second resolution
    _rename_field(fake_arcgis, "C3_Complaint_Type", "Complaint_Type")

    with pytest.raises(SchemaChanged) as exc:
        fetch_source("cct_service_requests", connector=_conn(fake_arcgis))

    msg = str(exc.value)
    assert "mapped field(s) missing" in msg
    assert "C3_Complaint_Type" in msg
    assert "Possible rename: C3_Complaint_Type -> Complaint_Type" in msg
    assert first.manifest["fetch_ts"] in msg
    assert "cct_service_requests.yaml" in msg
    assert exc.value.diff.missing_mapped == ["C3_Complaint_Type"]
    assert len(list_manifests("cct_service_requests")) == 1  # no second raw folder


def test_missing_mapped_field_fails_even_on_the_first_fetch(zones, fake_arcgis):
    _rename_field(fake_arcgis, "Ward", "Ward_2026")
    with pytest.raises(SchemaChanged, match="Ward") as exc:
        fetch_source("cct_service_requests", connector=_conn(fake_arcgis))
    assert exc.value.diff.previous_fetch_ts is None
    assert list_manifests("cct_service_requests") == []


def test_new_unmapped_field_is_recorded_and_the_run_continues(zones, fake_arcgis):
    fetch_source("cct_service_requests", connector=_conn(fake_arcgis))
    time.sleep(1.1)
    _add_field(fake_arcgis, "Priority")
    out = fetch_source("cct_service_requests", connector=_conn(fake_arcgis))
    changes = out.manifest["metadata"]["field_changes"]
    assert changes["added"] == ["Priority"]
    assert changes["removed"] == [] and changes["missing_mapped"] == []


def test_unchanged_fields_record_an_empty_diff(zones, fake_arcgis):
    out = fetch_source("cct_service_requests", connector=_conn(fake_arcgis))
    changes = out.manifest["metadata"]["field_changes"]
    assert changes == {"added": [], "removed": [], "missing_mapped": [], "previous_fetch_ts": None}


def test_compares_two_manifests_directly():
    src = get_source("cct_service_requests")
    before = list(src.staging.columns)
    after = copy.copy(before)
    after[after.index("Notification")] = "Notification_No"
    with pytest.raises(SchemaChanged) as exc:
        check_fields(src, after, before, "20261201T000000Z")
    assert exc.value.diff.removed == ["Notification"]
    assert exc.value.diff.added == ["Notification_No"]


def test_connectors_without_a_field_list_are_skipped():
    assert check_fields(get_source("cct_service_requests"), None, None) is None


def test_cli_exits_non_zero_with_a_clear_message(zones, fake_arcgis, monkeypatch, capsys):
    _rename_field(fake_arcgis, "CreatedOnDT", "Created_On_Date")
    monkeypatch.setattr(
        "pi_platform.pipeline.connector_for", lambda name: _conn(fake_arcgis)
    )
    assert main(["run", "cct_service_requests"]) == 2
    err = capsys.readouterr().err
    assert err.startswith("FAIL Schema change in cct_service_requests")
    assert "CreatedOnDT" in err
