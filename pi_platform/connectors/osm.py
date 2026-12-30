"""OpenStreetMap connector: a PBF extract that a person placed in the inbox.

`endpoint` is a file or bucket path, never a web address. The usual publisher of extracts,
Geofabrik, asks automatic clients in its robots.txt not to download PBF files, so this code does
not. A person downloads the file, and the connector checks it and stores it unchanged.

Staging keeps only the objects that match `staging.osm_tags`. Names of mappers are never read.
"""

from __future__ import annotations

import json
from typing import Any

import fsspec

from pi_platform.connectors.base import FetchResult, RawPart, RemoteResource
from pi_platform.registry.schema import SourceSpec

VERSION = "osm@0.1.0"


def _osmium():
    try:
        import osmium
    except ImportError as e:
        raise RuntimeError("the osm connector needs the `osm` extra: uv sync --extra osm") from e
    return osmium


class OsmConnector:
    version = VERSION

    def discover(self, source: SourceSpec, state: dict[str, Any]) -> list[RemoteResource]:
        if source.endpoint.startswith(("http://", "https://")):
            raise ValueError(
                f"{source.id}: an osm source reads a file from the inbox, not a web address. "
                "Geofabrik's robots.txt does not allow automatic downloads."
            )
        if state.get("where_override"):
            raise ValueError(f"{source.id}: an osm source has no bounded fetch")
        return [RemoteResource(source_id=source.id, url=source.endpoint)]

    def fetch(self, source: SourceSpec, resource: RemoteResource) -> FetchResult:
        osmium = _osmium()
        with fsspec.open(resource.url, "rb") as fh:
            content = fh.read()
        try:
            header = osmium.io.Reader(osmium.io.FileBuffer(content, "osm.pbf")).header()
        except RuntimeError as e:
            raise RuntimeError(f"{source.id}: {resource.url} is not an OSM PBF file: {e}") from e
        box = header.box()
        return FetchResult(
            resource=resource,
            parts=[RawPart(content, "pbf", resource.url, 200)],
            connector_version=self.version,
            metadata={
                "layer_name": resource.url.rsplit("/", 1)[-1],
                # The day the extract describes. None when the file does not say.
                "extract_date": header.get("osmosis_replication_timestamp") or None,
                "generator": header.get("generator") or None,
                "bounds": [box.bottom_left.lon, box.bottom_left.lat, box.top_right.lon, box.top_right.lat]
                if box.valid()
                else None,
            },
        )


def _matches(tags: dict[str, str], wanted: dict[str, list[str]]) -> bool:
    return any(k in tags and ("*" in values or tags[k] in values) for k, values in wanted.items())


def osm_records(content: bytes, wanted: dict[str, list[str]]) -> list[dict[str, Any]]:
    """One row per matching node, way or multipolygon.

    A node keeps its own point. Anything larger gets the middle of its bounding box, and
    `position` says which one a row has. An object that crosses the edge of the extract can lack
    nodes: it gets no point, so nobody mistakes a part of it for the whole.
    """
    if not wanted:
        raise ValueError("an osm source needs staging.osm_tags, the tags to keep")
    osmium = _osmium()
    buffer = osmium.io.FileBuffer(content, "osm.pbf")
    rows: list[dict[str, Any]] = []

    def add(kind: str, osm_id: int, tags: dict[str, str], points: list[tuple[float, float]] | None, position: str):
        lon = lat = None
        if points:
            lons, lats = [p[0] for p in points], [p[1] for p in points]
            lon, lat = (min(lons) + max(lons)) / 2, (min(lats) + max(lats)) / 2
        rows.append(
            {
                "osm_type": kind,
                "osm_id": osm_id,
                "name": tags.get("name"),
                "latitude": lat,
                "longitude": lon,
                "position": position if points else "missing",
                "tags": json.dumps(tags, ensure_ascii=False, sort_keys=True),
            }
        )

    # Only objects with a wanted key reach Python. Node locations are still collected for all.
    keys = osmium.filter.KeyFilter(*wanted)
    for obj in osmium.FileProcessor(buffer).with_areas(keys).with_filter(keys):
        tags = {t.k: t.v for t in obj.tags}
        if not _matches(tags, wanted):
            continue
        if obj.is_node():
            add("node", obj.id, tags, [(obj.location.lon, obj.location.lat)], "point")
        elif obj.is_way():
            complete = all(n.location.valid() for n in obj.nodes)
            points = [(n.location.lon, n.location.lat) for n in obj.nodes] if complete else None
            add("way", obj.id, tags, points, "bbox_centre")
        elif obj.is_area() and not obj.from_way():
            points = [(n.location.lon, n.location.lat) for ring in obj.outer_rings() for n in ring]
            add("relation", obj.orig_id(), tags, points, "bbox_centre")
    return rows
