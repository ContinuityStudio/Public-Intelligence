from __future__ import annotations

import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

import httpx
import pytest

from pi_platform.connectors.arcgis_rest import ArcGISRestConnector
from pi_platform.pipeline import fetch_source, stage_latest

FIX = Path(__file__).parent / "fixtures" / "arcgis"
DBT_DIR = Path(__file__).resolve().parent.parent / "transform"


class FakeArcGIS:
    """Serves fixture layers with ArcGIS-style keyset paging. Records every query."""

    def __init__(self, layers: dict[str, tuple[str, str]]):
        self.layers = {k: (json.loads((FIX / a).read_text()), json.loads((FIX / b).read_text()))
                       for k, (a, b) in layers.items()}
        self.queries: list[dict[str, str]] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        params = dict(request.url.params)
        for key, (layer, rows) in self.layers.items():
            if path.endswith(key):
                return httpx.Response(200, json=layer)
            if path.endswith(f"{key}/query"):
                self.queries.append(params)
                feats = rows["features"]
                order = params["orderByFields"].split()[0]
                def get(f, order=order):
                    return (f.get("attributes") or f.get("properties"))[order]

                m = re.search(rf"{order} > (\d+)", params["where"])
                if m:
                    feats = [f for f in feats if get(f) > int(m.group(1))]
                feats = sorted(feats, key=get)
                n = int(params["resultRecordCount"])
                page = feats[:n]
                body = {**{k: v for k, v in rows.items() if k != "features"}, "features": page}
                if len(feats) > n:
                    body["exceededTransferLimit"] = True
                return httpx.Response(200, json=body)
        return httpx.Response(404, json={"error": {"message": f"no fixture for {path}"}})

    def client(self) -> httpx.Client:
        return httpx.Client(transport=httpx.MockTransport(self.handler))


def make_fake_arcgis() -> FakeArcGIS:
    return FakeArcGIS({
        "schema_jan2023_iso/FeatureServer/0": ("sr_layer.json", "sr_rows.json"),
        "ODP_SPLIT_5/FeatureServer/6": ("wards_layer.json", "wards_rows.geojson"),
        "ODP_SPLIT_5/FeatureServer/3": ("suburbs_layer.json", "suburbs_rows.geojson"),
    })


@pytest.fixture
def fake_arcgis() -> FakeArcGIS:
    return make_fake_arcgis()


def stage_fixture_sources() -> None:
    """Fetch and stage every fixture source into the configured raw and lake zones.

    The end to end test points the zones at a tmp dir. CI leaves the defaults
    in place, then runs dbt build so data/warehouse.duckdb exists at the
    default path for the contract check.
    """
    conn = ArcGISRestConnector(client=make_fake_arcgis().client(), backoff_s=0)
    for sid in ("cct_wards_2026", "cct_official_suburbs", "cct_service_requests"):
        fetch_source(sid, connector=conn)
        stage_latest(sid)


@pytest.fixture
def zones(tmp_path, monkeypatch):
    raw, lake, wh = tmp_path / "raw", tmp_path / "lake", tmp_path / "wh.duckdb"
    monkeypatch.setenv("PI_RAW_URL", str(raw))
    monkeypatch.setenv("PI_LAKE_DIR", str(lake))
    monkeypatch.setenv("PI_WAREHOUSE", str(wh))
    return {"raw": raw, "lake": lake, "warehouse": wh}


@dataclass(frozen=True)
class FixtureWarehouse:
    path: Path
    raw: Path

    def copy(self, target: Path) -> Path:
        """A private copy, for tests that write to the warehouse."""
        return Path(shutil.copy(self.path, target))


@pytest.fixture(scope="session")
def fixture_warehouse(tmp_path_factory) -> FixtureWarehouse:
    """Raw to marts on the fixtures, built once per test session. dbt runs its own data tests too."""
    from dbt.cli.main import dbtRunner

    root = tmp_path_factory.mktemp("fixture_warehouse")
    with pytest.MonkeyPatch.context() as mp:
        for key, name in (("PI_RAW_URL", "raw"), ("PI_LAKE_DIR", "lake"), ("PI_WAREHOUSE", "wh.duckdb")):
            mp.setenv(key, str(root / name))
        mp.setenv("PI_GIT_SHA", "test")
        stage_fixture_sources()
        mp.chdir(DBT_DIR)
        res = dbtRunner().invoke(["build", "--profiles-dir", ".", "--target-path", str(root / "target")])
        assert res.success, res.exception
    return FixtureWarehouse(root / "wh.duckdb", root / "raw")
