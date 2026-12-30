from __future__ import annotations

import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

import duckdb
import httpx
import numpy as np
import pandas as pd
import pytest
import yaml

from pi_platform.claims.observations import build as build_claims
from pi_platform.config import domains_dir
from pi_platform.connectors.arcgis_rest import ArcGISRestConnector
from pi_platform.graph.build import build as build_graph
from pi_platform.pipeline import fetch_source, stage_latest
from pi_platform.registry.loader import load_registry
from pi_platform.stats.expected_range import Rule, expected_table
from pi_platform.stats.explain import Thresholds, explain
from pi_platform.stats.signals import standing_out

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


BUSY_WARDS = ("010", "043", "061", "092")


def busy_city(con: duckdb.DuckDBPyConnection) -> None:
    """Replaces the public monthly counts with four years of made-up ones, enough for expected ranges.

    Ward 061 has three times its usual supply failures in the latest two settled months, and ward 092 has
    almost no leaks. Everything else is chance and season.
    """
    rng = np.random.default_rng(2)
    months = pd.date_range("2022-10-01", periods=48, freq="MS")
    base = {"supply_failure": 40, "network_leak": 60, "water_quality": 2, "informal_settlement_water": 12}
    rows = []
    for ward in BUSY_WARDS:
        for group, level in base.items():
            season = 1 + 0.3 * np.cos(2 * np.pi * (months.month.to_numpy() - 7) / 12)
            counts = rng.poisson(level * season)
            if (ward, group) == ("061", "supply_failure"):
                counts[43:45] = 3 * counts[43:45].max()
            if (ward, group) == ("092", "network_leak"):
                counts[43:45] = 0
            rows += [(ward, m, group, int(n), t >= 45) for t, (m, n) in enumerate(zip(months, counts, strict=True))
                     if n > 0]
    frame = pd.DataFrame(rows, columns=["ward_2026", "month", "measure_group", "reports", "is_provisional"])
    frame["suppressed"] = frame["reports"] < 5
    frame.loc[frame["suppressed"], "reports"] = None
    con.register("busy", frame)
    con.execute("""create temp table lineage as select _source_ids, _raw_paths, _transform_run_id, population
        from pub.water_fault_reports where ward_2026 <> 'unknown' limit 1""")
    con.execute("delete from pub.water_fault_reports")
    con.execute("""insert into pub.water_fault_reports by name
        select b.* replace (cast(month as date) as month, cast(reports as bigint) as reports),
               if(suppressed, 'primary', null) as suppression_reason, reports * 1000 / population as per_1000,
               if(is_provisional, 'low', 'medium') as confidence, l.* from busy b, lineage l""")
    spec = yaml.safe_load((domains_dir() / "infrastructure" / "question.yaml").read_text(encoding="utf-8"))
    found = next(m for m in spec["measures"] if m["id"] == "expected_range")
    rule = Rule(found["interval_level"], found["window_months"], found["min_history_months"], found["min_expected"])
    reports = con.execute("from pub.water_fault_reports").df()
    expected = expected_table(reports, rule, 5)
    con.register("expected", expected)
    con.execute("delete from pub.water_fault_expected")
    con.execute("""insert into pub.water_fault_expected by name
        select e.* replace (cast(month as date) as month), if(band is null, 'low', 'medium') as confidence,
               l.* exclude (population) from expected e, lineage l""")
    signals = standing_out(expected, spec["signals"]["min_months"])
    con.register("signals", signals)
    con.execute("delete from pub.water_fault_signals")
    con.execute("""insert into pub.water_fault_signals by name
        select s.* replace (cast(since as date) as since, cast(until as date) as until), 'medium' as confidence,
               l.* exclude (population) from signals s, lineage l""")
    checks = spec["explanations"]
    con.register("checks", explain(
        signals, expected, reports, con.execute("from pub.reporting_intensity").df(),
        con.execute("from pub.water_fault_small_areas").df(), rule, Thresholds(**checks["thresholds"]), 5,
        [c["id"] for c in checks["checks"] if "needed" in c]))
    con.execute("delete from pub.water_fault_checks")
    con.execute("""insert into pub.water_fault_checks by name
        select c.* replace (cast(since as date) as since, cast(until as date) as until,
                            nullif(share, 'nan') as share, nullif(change_pct, 'nan') as change_pct),
               'low' as confidence, l.* exclude (population) from checks c, lineage l""")
