"""Ward shapes for the web map: small, and with shared borders kept shared (PLT-27).

The wards are simplified together as one coverage, so two neighbours keep the same line between them
and no gap or overlap appears. Corners are then rounded to about 10 metres, the same way for both.
These shapes are for drawing. Never assign a point to a ward with them.
"""

from __future__ import annotations

import json
from typing import Any

import duckdb

from pi_platform.registry.loader import load_registry

TOLERANCE = 0.0003  # degrees, about 30 m
DECIMALS = 4
SOURCE = "cct_wards_2026"


class WardShapeError(RuntimeError):
    pass


def _rounded(coords: Any) -> Any:
    """Rounds every corner and drops the repeats that rounding makes."""
    if isinstance(coords[0][0], (int, float)):
        out: list[list[float]] = []
        for x, y in coords:
            corner = [round(x, DECIMALS), round(y, DECIMALS)]
            if not out or out[-1] != corner:
                out.append(corner)
        return out
    rings = [_rounded(c) for c in coords]
    # An island smaller than the rounding collapses to a line. The ward itself never does.
    return [r for r in rings if not isinstance(r[0][0], (int, float)) or len(r) >= 4]


def _check(con: duckdb.DuckDBPyConnection, features: list[dict[str, Any]]) -> None:
    """Rounding can make a narrow shape cross itself. Such a map must not go out."""
    bad = con.execute(
        """
        select f.code from (select unnest(?) as code, unnest(?) as shape) f
        where not st_isvalid(st_geomfromgeojson(f.shape)) or st_isempty(st_geomfromgeojson(f.shape))
        """,
        [[f["id"] for f in features], [json.dumps(f["geometry"]) for f in features]],
    ).fetchall()
    if bad:
        raise WardShapeError(f"invalid after simplifying: {', '.join(b[0] for b in bad)}; change TOLERANCE")


def ward_shapes(con: duckdb.DuckDBPyConnection, tolerance: float = TOLERANCE) -> dict[str, Any]:
    """A GeoJSON FeatureCollection of the newest ward vintage, in ward order."""
    con.execute("load spatial")
    # Keep the third argument: in DuckDB 2.0 the two-argument form fails with an internal error.
    rows = con.execute(
        """
        with w as (
            select area_code, area_name, vintage, st_makevalid(geom) as geom,
                   row_number() over (order by area_code) as n
            from harm.harm_geo_boundary
            where boundary_set = 'cct_ward'
              and vintage = (select max(vintage) from harm.harm_geo_boundary where boundary_set = 'cct_ward')
        ),
        simple as (select st_coveragesimplify(list(geom order by n), ?, true) as g from w),
        parts as (select unnest(st_dump(g)) as d from simple)
        select w.area_code, w.area_name, w.vintage, st_asgeojson(d.geom)
        from parts join w on w.n = d.path[1] order by w.n
        """,
        [tolerance],
    ).fetchall()
    wards: dict[str, dict[str, Any]] = {}
    for code, name, vintage, shape in rows:
        geometry = json.loads(shape)
        polygons = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
        ward = wards.setdefault(code, {
            "type": "Feature",
            "id": f"cct:ward:{vintage}:{code}",
            "properties": {"ward_code": code, "name": name, "boundary_vintage": vintage},
            "geometry": {"type": "MultiPolygon", "coordinates": []},
        })
        ward["geometry"]["coordinates"] += [p for p in (_rounded(p) for p in polygons) if p]
    if not wards:
        raise WardShapeError("no ward boundaries in the warehouse; run dbt first")
    _check(con, list(wards.values()))
    spec = load_registry()[SOURCE]
    return {
        "type": "FeatureCollection",
        "source": {"source_id": SOURCE, "title": spec.title, "publisher": spec.publisher, "url": spec.endpoint,
                   "licence": spec.licence},
        "note": "Simplified for drawing. Not for deciding which ward an address is in.",
        "features": list(wards.values()),
    }
