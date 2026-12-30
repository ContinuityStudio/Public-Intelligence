"""Population per 2026 ward and H3 res 8 cell (PLT-02).

WorldPop's 100 m cells are summed into areas by cell centre, then scaled so that the wards add up
to the Stats SA total for Cape Town. The result is a small seed that is committed, because the
raster changes about once a year and is too large to fetch on every build:

    uv run --with rasterio python -m pi_platform.geo.population RASTER.tif WARDS.geojson

The year, the calibration total and the sources are set in
pi_platform/geo/population.yaml.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections.abc import Iterable
from pathlib import Path

import duckdb
import yaml
from pydantic import BaseModel, ConfigDict, Field

from pi_platform.config import REPO_ROOT

CONFIG = Path(__file__).with_name("population.yaml")
SEED = REPO_ROOT / "transform" / "seeds" / "geo_population.csv"
COLUMNS = ["area_type", "area_code", "vintage", "year", "population", "method", "source_ids"]

Cell = tuple[float, float, float]  # longitude and latitude of the centre, people


class PopulationConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    year: int
    ward_vintage: str
    h3_resolution: int = 8
    city_total: float = Field(gt=0)
    city_total_note: str
    method: str
    source_ids: list[str] = Field(min_length=1)


def load_config(path: Path = CONFIG) -> PopulationConfig:
    return PopulationConfig.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def ward_polygons(geojson: dict) -> list[tuple[str, str]]:
    """(3-digit ward code, geometry as GeoJSON text) per feature."""
    return [
        (str(int(f["properties"]["WARD_NAME"])).zfill(3), json.dumps(f["geometry"])) for f in geojson["features"]
    ]


def read_cells(raster: Path, bounds: tuple[float, float, float, float]) -> list[Cell]:
    """Centres and values of the populated cells inside `bounds` (west, south, east, north)."""
    import numpy as np
    import rasterio  # not a project dependency: only needed to rebuild the seed
    from rasterio.windows import from_bounds

    with rasterio.open(raster) as src:
        if src.crs.to_epsg() != 4326:
            raise ValueError(f"expected a raster in EPSG:4326, got {src.crs}")
        west, south, east, north = bounds
        window = from_bounds(west - 0.01, south - 0.01, east + 0.01, north + 0.01, transform=src.transform)
        window = window.round_offsets(op="floor").round_lengths(op="ceil")
        band = src.read(1, window=window, masked=True).filled(0)
        transform = src.window_transform(window)
    rows, cols = np.nonzero(band > 0)
    lon = transform.c + (cols + 0.5) * transform.a
    lat = transform.f + (rows + 0.5) * transform.e
    return list(zip(lon.tolist(), lat.tolist(), band[rows, cols].astype(float).tolist(), strict=True))


def build(cells: Iterable[Cell], wards: list[tuple[str, str]], cfg: PopulationConfig) -> tuple[list[dict], float]:
    """Rows of geo_population, and the scale factor that the calibration applied."""
    con = duckdb.connect()
    con.execute("INSTALL spatial; LOAD spatial; INSTALL h3 FROM community; LOAD h3;")
    con.execute("CREATE TABLE ward AS SELECT * FROM (VALUES ('', NULL::GEOMETRY)) t(code, geom) WHERE false")
    con.executemany("INSERT INTO ward SELECT ?, ST_GeomFromGeoJSON(?)", wards)
    lon, lat, people = (list(c) for c in zip(*cells, strict=True))
    con.execute(
        """
        CREATE TABLE cell AS
        SELECT i, lon, lat, people, ST_Point(lon, lat) AS pt
        FROM (SELECT unnest(range(len(?::DOUBLE[]))) AS i, unnest(?::DOUBLE[]) AS lon,
                     unnest(?::DOUBLE[]) AS lat, unnest(?::DOUBLE[]) AS people)
        """,
        [lon, lon, lat, people],
    )
    # A centre on a shared edge counts once: min(code) picks one ward.
    con.execute(
        """
        CREATE TABLE placed AS
        SELECT c.i, any_value(c.people) AS people, min(w.code) AS ward,
               any_value(h3_latlng_to_cell_string(c.lat, c.lon, ?)) AS h3
        FROM cell c JOIN ward w ON ST_Intersects(w.geom, c.pt) GROUP BY c.i
        """,
        [cfg.h3_resolution],
    )
    raw_total = con.execute("SELECT sum(people) FROM placed").fetchone()[0]
    if not raw_total:
        raise ValueError("no populated cell falls inside a ward")
    scale = cfg.city_total / raw_total
    sums = con.execute(
        f"""
        SELECT 'cct_ward', w.code, sum(p.people) FROM ward w LEFT JOIN placed p ON p.ward = w.code GROUP BY w.code
        UNION ALL
        SELECT 'h3_res{cfg.h3_resolution}', h3, sum(people) FROM placed GROUP BY h3
        ORDER BY 1, 2
        """
    ).fetchall()
    empty = [code for area, code, n in sums if area == "cct_ward" and not n]
    if empty:
        raise ValueError(f"wards with no population: {empty}")
    rows = [
        {
            "area_type": area,
            "area_code": code,
            "vintage": cfg.ward_vintage if area == "cct_ward" else "",
            "year": cfg.year,
            "population": round(n * scale, 1),
            "method": cfg.method,
            "source_ids": "|".join(cfg.source_ids),
        }
        for area, code, n in sums
    ]
    return rows, scale


def bounds_of(wards: list[tuple[str, str]]) -> tuple[float, float, float, float]:
    def points(node):
        if isinstance(node[0], (int, float)):
            yield node
        else:
            for child in node:
                yield from points(child)

    xy = [p for _, g in wards for p in points(json.loads(g)["coordinates"])]
    return min(p[0] for p in xy), min(p[1] for p in xy), max(p[0] for p in xy), max(p[1] for p in xy)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Rebuild transform/seeds/geo_population.csv")
    p.add_argument("raster", type=Path, help="WorldPop GeoTIFF named in the registry entry")
    p.add_argument("wards", type=Path, help="ward boundaries as GeoJSON, with WARD_NAME")
    p.add_argument("--out", type=Path, default=SEED)
    args = p.parse_args(argv)
    wards = ward_polygons(json.loads(args.wards.read_text(encoding="utf-8")))
    rows, scale = build(read_cells(args.raster, bounds_of(wards)), wards, load_config())
    with args.out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(wards)} wards, {len(rows) - len(wards)} H3 cells, scale factor {scale:.4f} -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
