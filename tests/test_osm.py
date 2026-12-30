"""PLT-12: the osm connector, on a small extract written by the test itself."""

from __future__ import annotations

import json

import osmium
import pandas as pd
import pytest
from osmium.osm.mutable import Node, Relation, Way

from pi_platform.connectors.osm import OsmConnector
from pi_platform.pipeline import fetch_source, stage_latest
from pi_platform.registry.schema import SourceSpec

WANTED = {"amenity": ["clinic", "hospital"], "shop": ["*"]}


def source(path, tags=WANTED) -> SourceSpec:
    return SourceSpec(
        id="test_osm",
        title="Test extract",
        publisher="OpenStreetMap contributors",
        connector="osm",
        endpoint=str(path),
        licence="ODbL 1.0",
        legal_basis="test",
        cadence="weekly",
        geography="point",
        temporal_grain="day",
        personal_data="none",
        sensitivity="public",
        owner_domain="healthcare_access",
        evidence_kind="reported",
        staging={"osm_tags": tags, "types": {"osm_id": "int", "latitude": "float", "longitude": "float"}},
    )


@pytest.fixture
def extract(tmp_path):
    path = tmp_path / "area.osm.pbf"
    header = osmium.io.Header()
    header.set("osmosis_replication_timestamp", "2026-12-29T20:00:00Z")
    square = {1: (18.0, -34.0), 2: (18.2, -34.0), 3: (18.2, -33.8), 4: (18.0, -33.8)}
    with osmium.SimpleWriter(str(path), header=header) as w:
        for i, loc in square.items():
            w.add_node(Node(id=i, location=loc))
        clinic = {"amenity": "clinic", "name": "Kliniek Één"}
        w.add_node(Node(id=10, location=(18.5, -33.9), tags=clinic, user="mapper"))
        w.add_node(Node(id=11, location=(18.6, -33.9), tags={"amenity": "bench"}))
        w.add_node(Node(id=12, location=(18.7, -33.9), tags={"shop": "spaza"}))
        w.add_way(Way(id=20, nodes=[1, 2, 3, 4, 1], tags={"amenity": "hospital"}))
        w.add_way(Way(id=21, nodes=[1, 2, 99], tags={"shop": "kiosk"}))
        w.add_way(Way(id=22, nodes=[1, 2, 3, 4, 1]))
        w.add_relation(
            Relation(id=30, members=[("w", 22, "outer")], tags={"type": "multipolygon", "amenity": "hospital"})
        )
    return path


def test_extract_is_stored_unchanged_and_matching_objects_are_staged(zones, extract):
    src = source(extract)
    m = fetch_source(src).manifest
    assert m["metadata"]["extract_date"] == "2026-12-29T20:00:00Z"
    with open(m["files"][0]["path"], "rb") as fh:
        assert fh.read() == extract.read_bytes()

    df = pd.read_parquet(stage_latest(src).path).set_index(["osm_type", "osm_id"])
    assert sorted(df.index) == [("node", 10), ("node", 12), ("relation", 30), ("way", 20), ("way", 21)]
    clinic, hospital, big = df.loc[("node", 10)], df.loc[("way", 20)], df.loc[("relation", 30)]
    assert (clinic["name"], clinic["position"]) == ("Kliniek Één", "point")
    assert (clinic["longitude"], clinic["latitude"]) == pytest.approx((18.5, -33.9))
    for row in (hospital, big):
        assert row["position"] == "bbox_centre"
        assert (row["longitude"], row["latitude"]) == pytest.approx((18.1, -33.9))
    assert json.loads(hospital["tags"]) == {"amenity": "hospital"}
    assert not df.astype(str).apply(lambda c: c.str.contains("mapper")).any().any()


def test_an_object_cut_by_the_edge_has_no_point(zones, extract):
    src = source(extract)
    fetch_source(src)
    df = pd.read_parquet(stage_latest(src).path)
    cut = df[df["osm_id"] == 21].iloc[0]
    assert cut["position"] == "missing" and pd.isna(cut["latitude"])


def test_web_addresses_are_refused():
    src = source("https://download.geofabrik.de/africa/south-africa-latest.osm.pbf")
    with pytest.raises(ValueError, match="robots.txt"):
        OsmConnector().discover(src, {})


def test_a_file_that_is_not_pbf_is_refused_and_not_stored(zones, tmp_path):
    bad = tmp_path / "page.osm.pbf"
    bad.write_bytes(b"<html>Not found</html>")
    with pytest.raises(RuntimeError, match="not an OSM PBF"):
        fetch_source(source(bad))
    assert not (zones["raw"] / "test_osm").exists()


def test_tags_to_keep_are_required(zones, extract):
    src = source(extract, tags={})
    fetch_source(src)
    with pytest.raises(ValueError, match="osm_tags"):
        stage_latest(src)
