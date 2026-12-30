"""Population per ward and H3 cell (PLT-02)."""

from __future__ import annotations

import csv
import json

import pytest

from pi_platform.geo.population import COLUMNS, SEED, bounds_of, build, load_config, ward_polygons
from pi_platform.registry.loader import load_registry


def square(name: str, west: float) -> dict:
    ring = [[west, -34.0], [west + 0.1, -34.0], [west + 0.1, -33.9], [west, -33.9], [west, -34.0]]
    return {"properties": {"WARD_NAME": name}, "geometry": {"type": "Polygon", "coordinates": [ring]}}


WARDS = ward_polygons({"features": [square("1", 18.4), square("2", 18.5)]})
CFG = load_config().model_copy(update={"city_total": 1000.0})


def test_cells_are_summed_by_centre_and_scaled_to_the_total():
    # Ward 001 has 30 people, ward 002 has 10. The last cell is outside both wards.
    cells = [(18.42, -33.95, 10.0), (18.47, -33.95, 20.0), (18.55, -33.95, 10.0), (18.7, -33.95, 99.0)]
    rows, scale = build(cells, WARDS, CFG)
    wards = {r["area_code"]: r["population"] for r in rows if r["area_type"] == "cct_ward"}
    assert scale == 25
    assert wards == {"001": 750.0, "002": 250.0}
    assert sum(r["population"] for r in rows if r["area_type"] == "h3_res8") == pytest.approx(1000)


def test_a_cell_on_a_shared_edge_counts_once():
    rows, scale = build([(18.45, -33.95, 1.0), (18.5, -33.95, 1.0), (18.55, -33.95, 2.0)], WARDS, CFG)
    assert scale == 250
    assert sum(r["population"] for r in rows if r["area_type"] == "cct_ward") == pytest.approx(1000)


def test_a_ward_without_population_is_an_error():
    with pytest.raises(ValueError, match="002"):
        build([(18.42, -33.95, 10.0)], WARDS, CFG)


def test_bounds():
    assert bounds_of(WARDS) == pytest.approx((18.4, -34.0, 18.6, -33.9))
    assert json.loads(WARDS[0][1])["type"] == "Polygon"


def test_committed_seed_adds_up_to_the_city_total():
    cfg = load_config()
    with SEED.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert list(rows[0]) == COLUMNS
    assert len({(r["area_type"], r["area_code"]) for r in rows}) == len(rows)
    for area_type in ("cct_ward", "h3_res8"):
        people = [float(r["population"]) for r in rows if r["area_type"] == area_type]
        assert min(people) >= 0
        assert sum(people) == pytest.approx(cfg.city_total, abs=0.05 * len(people))
    assert sum(r["area_type"] == "cct_ward" for r in rows) == 118
    assert {r["method"] for r in rows} == {cfg.method}
    assert set(rows[0]["source_ids"].split("|")) <= set(load_registry())
