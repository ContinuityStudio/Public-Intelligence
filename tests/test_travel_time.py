"""PLT-14: travel times. The rules run on a made-up engine; the last test runs r5py itself when it is installed.

    uv run --with r5py==1.1.7 pytest tests/test_travel_time.py
"""

from __future__ import annotations

import importlib.util
import zipfile
from datetime import date, datetime

import osmium
import pandas as pd
import pytest
from osmium.osm.mutable import Node, Way

from pi_platform.cli import main
from pi_platform.routing import travel_time as tt

LAT, STEP = -33.95, 0.002  # a straight road, about 185 m between nodes
TUESDAY = datetime(2026, 12, 1, 7, 0)
FEED = {
    "agency.txt": "agency_id,agency_name,agency_url,agency_timezone\na,Test,https://example.org,Africa/Johannesburg",
    "stops.txt": f"stop_id,stop_name,stop_lat,stop_lon\ns1,West,{LAT},18.5\ns2,East,{LAT},18.6",
    "routes.txt": "route_id,agency_id,route_short_name,route_long_name,route_type\nr,a,1,One,3",
    "trips.txt": "route_id,service_id,trip_id\n" + "\n".join(f"r,wk,t{i}" for i in range(13)),
    "stop_times.txt": "trip_id,arrival_time,departure_time,stop_id,stop_sequence\n" + "\n".join(
        f"t{i},{7 + i // 6:02d}:{i % 6}0:00,{7 + i // 6:02d}:{i % 6}0:00,s1,1\n"
        f"t{i},{7 + (i + 1) // 6:02d}:{(i + 1) % 6}0:00,{7 + (i + 1) // 6:02d}:{(i + 1) % 6}0:00,s2,2"
        for i in range(13)),
    "calendar.txt": "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\n"
                    "wk,1,1,1,1,1,0,0,20261101,20261231",
    "calendar_dates.txt": "service_id,date,exception_type\nwk,20261216,2\nwk,20261205,1",
}


@pytest.fixture
def files(tmp_path):
    roads, feed = tmp_path / "area.osm.pbf", tmp_path / "feed.zip"
    with osmium.SimpleWriter(str(roads)) as w:
        for i in range(51):
            w.add_node(Node(id=i + 1, location=(18.5 + i * STEP, LAT)))
            w.add_node(Node(id=i + 101, location=(18.5 + i * STEP, LAT + STEP)))
        w.add_way(Way(id=1, nodes=list(range(1, 52)), tags={"highway": "residential", "name": "Test Road"}))
        for i in range(51):  # side streets, because R5 leaves out road networks with fewer than 40 junctions
            w.add_way(Way(id=i + 2, nodes=[i + 1, i + 101], tags={"highway": "residential"}))
    with zipfile.ZipFile(feed, "w") as z:
        for name, text in FEED.items():
            z.writestr(name, text)
    return roads, feed


def points(**places) -> pd.DataFrame:
    return pd.DataFrame([(k, *v) for k, v in places.items()], columns=["id", "latitude", "longitude"])


HOMES = points(west=(LAT, 18.5), far=(LAT, 18.55))
CLINICS = points(near=(LAT, 18.51), east=(LAT, 18.6))


class Fake:
    calls = 0

    def __call__(self, osm, gtfs, origins, destinations, mode, depart, window, limit):
        self.calls += 1
        return pd.DataFrame({"origin_id": ["west"], "dest_entity_id": ["near"], "minutes": [15.0]})


def test_every_pair_has_a_row_and_a_missing_route_stays_empty(files, tmp_path):
    engine = Fake()
    path, note = tt.matrix(files[0], [files[1]], HOMES, CLINICS, ["walk", "transit"], TUESDAY, engine=engine,
                           out=tmp_path / "out")
    df = pd.read_parquet(path)
    assert list(df.columns) == tt.COLUMNS and len(df) == 8 == note["rows"]
    assert df["minutes"].notna().sum() == 2 and note["without_route"] == {"walk": 3, "transit": 3}
    transit = df[df["mode"] == "transit"].drop_duplicates("origin_id").set_index("origin_id")
    assert transit["scheduled_stop_near"].to_dict() == {"west": True, "far": False}
    assert df.loc[df["mode"] == "walk", "scheduled_stop_near"].isna().all()
    assert note["origins_without_scheduled_stop"] == 1
    assert any("Minibus taxis" in line for line in note["limits"])


def test_a_matrix_is_computed_once_per_release(files, tmp_path):
    engine = Fake()

    def go(**change):
        args = {"osm": files[0], "gtfs": [], "origins": HOMES, "destinations": CLINICS, "modes": ["walk"],
                "depart": TUESDAY, "engine": engine, "out": tmp_path / "out"} | change
        return tt.matrix(**args)[1]["run_id"]

    first = go()
    assert go() == first == go(origins=HOMES[::-1]) and engine.calls == 1
    assert go(depart=datetime(2026, 12, 1, 8)) != first and engine.calls == 2
    files[0].write_bytes(files[0].read_bytes() + b"new release")
    assert go() != first and engine.calls == 3


def test_a_timetable_must_run_on_the_day(files):
    feed = files[1]
    assert tt.services_on(feed, date(2026, 12, 1)) == {"wk"}
    assert tt.services_on(feed, date(2026, 12, 5)) == {"wk"}  # a Saturday that was added
    for day in (date(2026, 12, 6), date(2026, 12, 16), date(2027, 1, 5)):  # Sunday, removed, expired
        assert tt.services_on(feed, day) == set()


@pytest.mark.parametrize("change, message", [
    ({"modes": ["transit"], "gtfs": []}, "needs a timetable"),
    ({"modes": ["transit"], "depart": datetime(2027, 1, 5, 7)}, "no trips run on 2027-01-05"),
    ({"modes": ["taxi"]}, "modes must be"),
    ({"origins": points(a=(LAT, None))}, "no usable coordinates for a"),
    ({"origins": pd.concat([HOMES, HOMES])}, "its own id"),
    ({"origins": HOMES[:0]}, "no points"),
    ({"window": 0}, "at least one minute"),
    ({"engine": lambda *a: pd.DataFrame({"origin_id": [], "dest_entity_id": [], "minutes": []}, dtype=object)},
     "no route was found"),
])
def test_input_that_would_mislead_is_refused(files, tmp_path, change, message):
    args = {"osm": files[0], "gtfs": [files[1]], "origins": HOMES, "destinations": CLINICS, "modes": ["walk"],
            "depart": TUESDAY, "engine": Fake(), "out": tmp_path / "out"} | change
    with pytest.raises(ValueError, match=message):
        tt.matrix(**args)
    assert not (tmp_path / "out").exists()


def test_origins_can_be_h3_cells(tmp_path):
    path = tmp_path / "cells.csv"
    path.write_text("id,population\n88ad360001fffff,2665.3\n")
    row = tt.read_points(path).iloc[0]
    assert -35 < row["latitude"] < -33 and 18 < row["longitude"] < 20


@pytest.mark.skipif(importlib.util.find_spec("r5py") is not None, reason="r5py is installed")
def test_the_command_says_what_to_install(files, tmp_path, capsys):
    HOMES.to_csv(tmp_path / "o.csv", index=False)
    CLINICS.to_csv(tmp_path / "d.csv", index=False)
    assert main(["travel-times", "--osm", str(files[0]), "--origins", str(tmp_path / "o.csv"), "--destinations",
                 str(tmp_path / "d.csv"), "--depart", "2026-12-01T07:00"]) == 1
    assert "--with r5py" in capsys.readouterr().out


@pytest.mark.skipif(importlib.util.find_spec("r5py") is None, reason="r5py is not a project dependency")
def test_r5py_gives_the_times_that_the_map_implies(files, tmp_path):
    path, _ = tt.matrix(files[0], [files[1]], HOMES, CLINICS, ["walk", "transit", "car"], TUESDAY, window=30,
                        out=tmp_path / "out")
    minutes = pd.read_parquet(path).set_index(["mode", "origin_id", "dest_entity_id"])["minutes"]
    assert 11 <= minutes["walk", "west", "near"] <= 18        # 0.92 km at 3.6 to 5 km/h
    assert pd.isna(minutes["walk", "west", "east"])           # 9.2 km takes more than two hours
    assert 10 <= minutes["transit", "west", "east"] <= 25     # 10 minutes on the bus and up to 10 waiting
    assert minutes["car", "west", "east"] < 30
