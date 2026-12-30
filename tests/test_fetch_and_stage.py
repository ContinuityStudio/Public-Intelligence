from __future__ import annotations

import json
import time

import pandas as pd
import pytest

from pi_platform.connectors.arcgis_rest import ArcGISRestConnector
from pi_platform.pipeline import fetch_source, stage_latest
from pi_platform.registry.loader import get_source
from pi_platform.staging.stage import NAT_AS_MS, StagingFailed, _cast


def _conn(fake):
    return ArcGISRestConnector(client=fake.client(), backoff_s=0)


def test_keyset_paging_fetches_every_row_once(zones, fake_arcgis):
    out = fetch_source("cct_service_requests", connector=_conn(fake_arcgis))
    m = out.manifest
    expected = len(json.loads(open("tests/fixtures/arcgis/sr_rows.json").read())["features"])
    assert m["rows"] == expected
    assert len(m["files"]) == -(-expected // 10)  # page size 10 from fixture layer
    assert m["request"]["params"]["mode"] == "full"
    assert m["watermark"] is not None
    # Raw bytes are stored exactly and named by hash.
    for f in m["files"]:
        data = open(f["path"], "rb").read()
        assert f["path"].endswith(f"{f['sha256']}.json")
        assert len(data) == f["bytes"]


def test_unchanged_refetch_writes_manifest_only_and_skips_staging(zones, fake_arcgis):
    src = get_source("cct_wards_2026")
    first = fetch_source(src, connector=_conn(fake_arcgis))
    time.sleep(1.1)  # fetch_ts has 1-second resolution
    second = fetch_source(src, connector=_conn(fake_arcgis))
    assert not first.unchanged and second.unchanged
    assert second.manifest["files"][0]["path"] == first.manifest["files"][0]["path"]
    assert stage_latest(src).skipped


def test_incremental_uses_watermark_and_bounded_does_not_move_it(zones, fake_arcgis):
    conn = _conn(fake_arcgis)
    full = fetch_source("cct_service_requests", connector=conn)
    time.sleep(1.1)
    fetch_source("cct_service_requests", where_override="1=0", connector=conn)
    time.sleep(1.1)
    inc = fetch_source("cct_service_requests", connector=conn)
    assert inc.manifest["request"]["params"]["mode"] == "incremental"
    assert "ChangedOnDT >= TIMESTAMP" in inc.manifest["request"]["params"]["where"]
    assert full.manifest["watermark"] is not None


def test_staging_types_lineage_and_tidy(zones, fake_arcgis):
    fetch_source("cct_service_requests", connector=_conn(fake_arcgis))
    res = stage_latest("cct_service_requests")
    df = pd.read_parquet(res.path)
    assert str(df["created_on"].dtype) == "datetime64[ns, UTC]"
    for col in ("_source_id", "_raw_path", "_fetch_ts", "_row_num", "_staged_run_id"):
        assert df[col].notna().all()
    assert (df["_staged_run_id"] == res.run_id).all()
    assert "notification_type_text" in df and "Notification" not in df


def test_leaked_no_date_marker_is_read_as_missing():
    df = _cast(pd.DataFrame({"d": [NAT_AS_MS, None, 1788220800000]}), {"d": "datetime_ms"})
    assert df["d"].isna().tolist() == [True, True, False]
    assert str(df["d"].dtype) == "datetime64[ns, UTC]"


def test_bad_coordinates_quarantine_the_release(zones, fake_arcgis):
    rows = fake_arcgis.layers["schema_jan2023_iso/FeatureServer/0"][1]
    rows["features"][0]["attributes"]["Latitude"] = 51.5  # London, not Cape Town
    fetch_source("cct_service_requests", connector=_conn(fake_arcgis))
    with pytest.raises(StagingFailed):
        stage_latest("cct_service_requests")
    assert list((zones["lake"] / "quarantine" / "cct_service_requests").glob("*/report.json"))
    assert not (zones["lake"] / "staged" / "cct_service_requests").exists()
