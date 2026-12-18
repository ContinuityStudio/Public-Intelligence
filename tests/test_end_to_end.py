"""Phase 0 exit test: one source flows raw -> staged -> harmonised with lineage."""

from __future__ import annotations

import os
from pathlib import Path

import duckdb
from dbt.cli.main import dbtRunner

from pi_platform.connectors.arcgis_rest import ArcGISRestConnector
from pi_platform.pipeline import fetch_source, stage_latest

DBT_DIR = Path(__file__).resolve().parent.parent / "transform"


def test_raw_to_harmonised_with_lineage(zones, fake_arcgis, monkeypatch):
    conn = ArcGISRestConnector(client=fake_arcgis.client(), backoff_s=0)
    for sid in ("cct_wards_2026", "cct_service_requests"):
        fetch_source(sid, connector=conn)
        stage_latest(sid)

    monkeypatch.chdir(DBT_DIR)
    os.environ["PI_GIT_SHA"] = "test"
    res = dbtRunner().invoke(["build", "--profiles-dir", ".", "--target-path", str(zones["raw"].parent / "target")])
    assert res.success, res.exception

    con = duckdb.connect(str(zones["warehouse"]))
    one = lambda q: con.execute(q).fetchone()  # noqa: E731

    n_rows, n_ids = one("select count(*), count(distinct notification_id) from harm.harm_service_request")
    assert n_rows == n_ids  # repeated Notification ID collapsed to one row

    # The repeated ID kept the later edit (it has a completion date).
    assert one("""select count(*) from harm.harm_service_request
                  where notification_id = 1023817752 and completed_date is not null""")[0] == 1

    # Ward normalisation: "000" -> null, all codes zero-padded to 3 digits.
    assert one("select count(*) from harm.harm_service_request where ward_reported_code = '000'")[0] == 0
    assert one("""select count(*) from harm.harm_service_request
                  where ward_reported_code is not null and length(ward_reported_code) <> 3""")[0] == 0

    # Spatial keys: every point lands in one of the four fixture wards and gets an H3 cell.
    assert one("""select count(*) from harm.harm_service_request
                  where geo_precision = 'point' and (ward_2026_from_point is null or h3_r8 is null)""")[0] == 0
    assert one("select count(*) from harm.harm_service_request where geo_precision = 'none'")[0] >= 1

    # Row lineage: every row names its source, raw file and transform run, and the run is audited.
    assert one("""select count(*) from harm.harm_service_request
                  where _source_ids is null or _raw_paths[1] is null or _transform_run_id is null""")[0] == 0
    run_ids = {r[0] for r in con.execute("select run_id from audit.transform_run").fetchall()}
    assert one("select any_value(_transform_run_id) from harm.harm_service_request")[0] in run_ids
    staged_run = one("select any_value(_staged_run_id) from harm.harm_service_request")[0]
    assert staged_run in run_ids
    raw_path = one("select any_value(_raw_paths[1]) from harm.harm_service_request")[0]
    assert Path(raw_path).exists()
