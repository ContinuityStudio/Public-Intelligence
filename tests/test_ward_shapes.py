"""Ward shapes for the web map (PLT-27).

The fixtures hold four real wards. A made-up city of 118 wards with wavy borders covers the full number.
"""

from __future__ import annotations

import gzip
import json
import math

import duckdb
import pytest
from fastapi.testclient import TestClient

from pi_platform.geo.ward_shapes import WardShapeError, ward_shapes
from serving.api.app import create_app

MAX_BYTES = 100_000
WARDS = 118
COLUMNS, ROWS, SIZE, STEPS = 10, 12, 0.04, 200


def _corner(x: float, y: float) -> str:
    """The same bend for every ward that touches this point, so borders stay shared."""
    return f"{18.3 + x * SIZE + 0.003 * math.sin(9 * y):.12f} {-34.3 + y * SIZE + 0.003 * math.sin(9 * x):.12f}"


def _wavy(n: int) -> str:
    col, row = n % COLUMNS, n // COLUMNS
    steps = [i / STEPS for i in range(STEPS)]
    ring = ([(col + s, row) for s in steps] + [(col + 1, row + s) for s in steps]
            + [(col + 1 - s, row + 1) for s in steps] + [(col, row + 1 - s) for s in steps] + [(col, row)])
    return "POLYGON((" + ", ".join(_corner(x, y) for x, y in ring) + "))"


@pytest.fixture(scope="module")
def city(tmp_path_factory):
    path = tmp_path_factory.mktemp("city") / "wh.duckdb"
    with duckdb.connect(str(path)) as con:
        con.execute("load spatial")
        con.execute("create schema harm")
        con.execute(
            "create table harm.harm_geo_boundary as select 'cct_ward' as boundary_set, '2026' as vintage, code as "
            "area_code, 'Ward ' || code as area_name, st_geomfromtext(shape) as geom "
            "from (select unnest(?) as code, unnest(?) as shape)",
            [[f"{n + 1:03}" for n in range(WARDS)], [_wavy(n) for n in range(WARDS)]],
        )
    return path


@pytest.fixture(scope="module")
def real(fixture_warehouse, tmp_path_factory):
    return fixture_warehouse.copy(tmp_path_factory.mktemp("wards") / "wh.duckdb")


@pytest.fixture(scope="module", params=["city", "real"])
def drawn(request):
    """The simplified map, beside the shapes that it was made from."""
    path = request.getfixturevalue(request.param)
    with duckdb.connect() as con:
        con.execute("load spatial")
        con.execute(f"attach '{path}' as wh (read_only)")
        con.execute("use wh")
        features = ward_shapes(con)["features"]
        con.execute(
            "create temp table w as select code, st_geomfromgeojson(shape) as geom "
            "from (select unnest(?) as code, unnest(?) as shape)",
            [[f["properties"]["ward_code"] for f in features], [json.dumps(f["geometry"]) for f in features]],
        )
        con.execute(
            "create temp table original as select area_code as code, st_makevalid(geom) as geom "
            "from harm.harm_geo_boundary where boundary_set = 'cct_ward'"
        )
        yield con


def test_the_whole_city_is_served_small(city):
    with duckdb.connect(str(city), read_only=True) as con:
        doc = ward_shapes(con)
    assert [f["properties"]["ward_code"] for f in doc["features"]] == [f"{n:03}" for n in range(1, WARDS + 1)]
    assert len(gzip.compress(json.dumps(doc).encode())) < MAX_BYTES


def test_the_endpoint_gives_names_source_and_licence(real):
    with TestClient(create_app(str(real), preview=False)) as api:
        response = api.get("/wards")
        assert api.get("/wards").content == response.content
    assert response.status_code == 200 and response.headers["content-encoding"] == "gzip"
    assert response.headers["content-type"] == "application/geo+json"
    doc = response.json()
    assert "cct:ward:2026:061" in {f["id"] for f in doc["features"]}
    assert all(f["properties"]["name"] and f["properties"]["boundary_vintage"] == "2026" for f in doc["features"])
    assert doc["source"]["source_id"] == "cct_wards_2026" and doc["source"]["licence"]


def test_every_shape_is_valid(drawn):
    assert drawn.execute(
        "select count(*) = (select count(*) from original), bool_and(st_isvalid(geom) and not st_isempty(geom)) from w"
    ).fetchone() == (True, True)


def test_neighbours_leave_no_gap_and_no_overlap(drawn):
    overlap, holes = drawn.execute(
        """
        with u as (select st_union_agg(geom) as g, sum(st_area(geom)) as total from w)
        select total - st_area(g),
               (select sum(st_numinteriorrings(p.geom)) from (select unnest(st_dump(g)) as p))
        from u
        """
    ).fetchone()
    assert abs(overlap) < 1e-12 and holes == 0


def test_every_ward_keeps_its_place(drawn):
    worst = drawn.execute(
        "select min(st_area(st_intersection(w.geom, o.geom)) / st_area(o.geom)) from w join original o using (code)"
    ).fetchone()[0]
    assert worst > 0.95


def test_a_map_without_wards_is_refused(con):
    con.execute("delete from harm.harm_geo_boundary")
    with pytest.raises(WardShapeError, match="no ward boundaries"):
        ward_shapes(con)
