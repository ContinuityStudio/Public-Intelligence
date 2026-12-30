from __future__ import annotations

import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

import duckdb
import httpx
import pytest
import yaml

from pi_platform.claims.observations import build as build_claims
from pi_platform.config import domains_dir
from pi_platform.connectors.arcgis_rest import ArcGISRestConnector
from pi_platform.graph.build import build as build_graph
from pi_platform.pipeline import fetch_source, stage_latest
from pi_platform.registry.loader import load_registry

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


@pytest.fixture
def con(fixture_warehouse, tmp_path):
    with duckdb.connect(str(fixture_warehouse.copy(tmp_path / "wh.duckdb"))) as c:
        yield c


def publish_pack(root: Path) -> Path:
    """A copy of the topic packs in which the water contract is published and every gate is signed."""
    shutil.copytree(domains_dir(), root)
    contract = root / "infrastructure/contracts/water_fault_reports.v1.yaml"
    contract.write_text(contract.read_text().replace("status: draft", "status: published"))
    question = root / "infrastructure/question.yaml"
    doc = yaml.safe_load(question.read_text())
    for gate in doc["gates"].values():
        gate["status"] = "pass"
    doc["gates"]["data"]["signed_by"] = doc["gates"]["method"]["domain_reviewer"] = "test"
    question.write_text(yaml.safe_dump(doc))
    return root / "infrastructure"


def cover_ward_61(con: duckdb.DuckDBPyConnection) -> None:
    """Everything the coverage bar asks for: a year of visible months, claims and the graph.

    Call it with PI_DOMAINS_DIR set to a folder made by `publish_pack`.
    """
    con.execute("""insert into pub.water_fault_reports by name
        select * exclude (m) replace (
            cast(m as date) as month, false as is_provisional, false as suppressed, 9 as reports)
        from (select * from pub.water_fault_reports where ward_2026 = '061' limit 1),
             generate_series(date '2023-01-01', date '2023-12-01', interval 1 month) t(m)""")
    build_claims(con, "infrastructure", "t", list(load_registry()))
    build_graph(con)


@pytest.fixture
def pack(tmp_path, monkeypatch):
    folder = publish_pack(tmp_path / "domains")
    monkeypatch.setenv("PI_DOMAINS_DIR", str(folder.parent))
    return folder


@pytest.fixture
def ready(con, pack):
    cover_ward_61(con)
    return con
