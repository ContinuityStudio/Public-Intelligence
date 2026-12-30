"""Travel-time matrices, computed once per road and timetable release (PLT-14).

    uv run --with r5py==1.1.7 pi travel-times --osm area.osm.pbf --gtfs feed.zip \\
        --origins origins.csv --destinations clinics.csv --mode walk transit --depart 2026-12-01T07:00

r5py needs Java 21 or newer and brings large dependencies, so it is not a project dependency. The
road extract and the timetable are files that a person downloaded: this code fetches neither.

Every origin, destination and mode has a row. `minutes` is empty when no route was found within the
limit, so a gap can never be mistaken for a short trip.

A timetable describes scheduled service. It says nothing about delays, and minibus taxis are not in
it. Each transit row therefore says whether a scheduled stop is near the origin.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import zipfile
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from pi_platform import config
from pi_platform.provenance.runs import git_sha

VERSION = "travel_time@0.1.0"
MODES = ("walk", "transit", "car")
STOP_RADIUS_M = 1000
LIMITS = [
    "Scheduled service only: delays and cancelled trips are not included.",
    "Minibus taxis are not in the timetable, so transit times can overstate how hard a place is to reach.",
    "Car times use speed limits, not traffic.",
]
COLUMNS = ["origin_id", "dest_entity_id", "mode", "depart_at", "window_minutes", "minutes", "scheduled_stop_near",
           "run_id"]

# (osm, gtfs, origins, destinations, mode, depart, window, limit) -> origin_id, dest_entity_id, minutes
Engine = Callable[[Path, list[Path], pd.DataFrame, pd.DataFrame, str, datetime, int, int], pd.DataFrame]


def file_hash(path: Path) -> str:
    with open(path, "rb") as fh:
        return hashlib.file_digest(fh, "sha256").hexdigest()


def read_points(path: Path) -> pd.DataFrame:
    """A CSV with `id` and either `latitude` and `longitude`, or an H3 cell as the id."""
    df = pd.read_csv(path, dtype={"id": str})
    if "id" not in df:
        raise ValueError(f"{path}: needs an `id` column")
    if not {"latitude", "longitude"} <= set(df):
        with duckdb.connect() as con:
            con.execute("install h3 from community; load h3")
            df = con.execute("select id, h3_cell_to_lat(id) latitude, h3_cell_to_lng(id) longitude from df").df()
    return check_points(df[["id", "latitude", "longitude"]], str(path))


def check_points(df: pd.DataFrame, name: str) -> pd.DataFrame:
    if df.empty:
        raise ValueError(f"{name}: no points")
    if df["id"].isna().any() or df["id"].duplicated().any():
        raise ValueError(f"{name}: every point needs its own id")
    good = df["latitude"].between(-90, 90) & df["longitude"].between(-180, 180)
    if not good.all():
        raise ValueError(f"{name}: no usable coordinates for {', '.join(df.loc[~good, 'id'].head(5))}")
    return df.reset_index(drop=True)


def _table(feed: Path, name: str) -> list[dict[str, str]]:
    with zipfile.ZipFile(feed) as z:
        if name not in z.namelist():
            return []
        with z.open(name) as fh:
            return list(csv.DictReader(io.TextIOWrapper(fh, "utf-8-sig")))


def services_on(feed: Path, day: date) -> set[str]:
    """Service IDs that run on `day`. Without this check an expired feed gives walking times as transit times."""
    key, weekday = f"{day:%Y%m%d}", f"{day:%A}".lower()
    running = {r["service_id"] for r in _table(feed, "calendar.txt")
               if r["start_date"] <= key <= r["end_date"] and r[weekday] == "1"}
    for r in _table(feed, "calendar_dates.txt"):
        if r["date"] == key:
            (running.add if r["exception_type"] == "1" else running.discard)(r["service_id"])
    return running & {r["service_id"] for r in _table(feed, "trips.txt")}


def stop_near(points: pd.DataFrame, feeds: list[Path], radius_m: float = STOP_RADIUS_M) -> list[bool]:
    """Whether a scheduled stop lies within a straight line of `radius_m` of each point."""
    stops = [(r["stop_lat"], r["stop_lon"]) for f in feeds for r in _table(f, "stops.txt")
             if r.get("stop_lat") and r.get("stop_lon")]
    if not stops:
        return [False] * len(points)
    lat, lon = np.radians(np.array(stops, dtype=float)).T
    near = []
    for p in points.itertuples():
        a, o = np.radians(p.latitude), np.radians(p.longitude)
        h = np.sin((lat - a) / 2) ** 2 + np.cos(a) * np.cos(lat) * np.sin((lon - o) / 2) ** 2
        near.append(bool((2 * 6_371_000 * np.arcsin(np.sqrt(h))).min() <= radius_m))
    return near


def r5_engine(osm: Path, gtfs: list[Path], origins: pd.DataFrame, destinations: pd.DataFrame, mode: str,
              depart: datetime, window: int, limit: int) -> pd.DataFrame:
    try:
        import geopandas as gpd
        import r5py
    except ImportError as e:
        raise RuntimeError("travel times need r5py and Java 21: uv run --with r5py==1.1.7 pi travel-times ...") from e
    m = r5py.TransportMode
    modes = {"walk": [m.WALK], "transit": [m.TRANSIT, m.WALK], "car": [m.CAR]}[mode]

    def points(df: pd.DataFrame):
        return gpd.GeoDataFrame({"id": df["id"]}, geometry=gpd.points_from_xy(df["longitude"], df["latitude"]),
                                crs="EPSG:4326")

    # Only transit trips need the timetable, and it must not change the other modes.
    network = r5py.TransportNetwork(osm, gtfs if mode == "transit" else [])
    out = r5py.TravelTimeMatrix(
        network, origins=points(origins), destinations=points(destinations), transport_modes=modes, departure=depart,
        departure_time_window=timedelta(minutes=window), max_time=timedelta(minutes=limit),
        snap_to_network=True,
    )
    return pd.DataFrame({"origin_id": out["from_id"], "dest_entity_id": out["to_id"], "minutes": out["travel_time"]})


def matrix(osm: Path, gtfs: list[Path], origins: pd.DataFrame, destinations: pd.DataFrame, modes: list[str],
           depart: datetime, window: int = 60, limit: int = 120, engine: Engine = r5_engine,
           out: Path | None = None) -> tuple[Path, dict]:
    """Compute a matrix, or return the stored one when the same inputs were used before."""
    if not modes or set(modes) - set(MODES) or len(set(modes)) != len(modes):
        raise ValueError(f"modes must be different ones of {', '.join(MODES)}")
    if window < 1 or limit < 1:
        raise ValueError("the window and the limit must be at least one minute")
    if depart.tzinfo:
        raise ValueError("give the departure in local time, without a time zone")
    origins, destinations = check_points(origins, "origins"), check_points(destinations, "destinations")
    if "transit" in modes:
        if not gtfs:
            raise ValueError("transit needs a timetable (GTFS)")
        for feed in gtfs:
            if not services_on(feed, depart.date()):
                raise ValueError(f"{feed.name}: no trips run on {depart:%Y-%m-%d}")

    inputs = {
        "version": VERSION, "osm": file_hash(osm), "gtfs": sorted(file_hash(f) for f in gtfs),
        "origins": origins.sort_values("id").to_csv(index=False),
        "destinations": destinations.sort_values("id").to_csv(index=False),
        "modes": sorted(modes), "depart_at": depart.isoformat(), "window_minutes": window, "limit_minutes": limit,
    }
    run_id = hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()[:32]
    folder = out or Path(config.lake_url()) / "travel_time"
    path, note = folder / f"{run_id}.parquet", folder / f"{run_id}.json"
    if path.exists() and note.exists():
        return path, json.loads(note.read_text())

    near = dict(zip(origins["id"], stop_near(origins, gtfs), strict=True)) if "transit" in modes else {}
    pairs = origins[["id"]].rename(columns={"id": "origin_id"}).merge(
        destinations[["id"]].rename(columns={"id": "dest_entity_id"}), how="cross")
    parts = []
    for mode in modes:
        found = engine(osm, gtfs, origins, destinations, mode, depart, window, limit)
        part = pairs.merge(found, how="left", on=["origin_id", "dest_entity_id"], validate="one_to_one")
        part["mode"] = mode
        part["scheduled_stop_near"] = part["origin_id"].map(near) if mode == "transit" else None
        parts.append(part.astype({"minutes": "Float64", "scheduled_stop_near": "boolean"}))
    df = pd.concat(parts, ignore_index=True)
    df["depart_at"], df["window_minutes"], df["run_id"] = depart, window, run_id
    df = df[COLUMNS]
    if df["minutes"].notna().sum() == 0:
        raise ValueError("no route was found for any pair: check that the points lie inside the road extract")

    manifest = {
        "run_id": run_id, "version": VERSION, "git_sha": git_sha(), "created_at": datetime.now(UTC).isoformat(),
        "osm": {"file": osm.name, "sha256": inputs["osm"]},
        "gtfs": [{"file": f.name, "sha256": file_hash(f)} for f in gtfs],
        "modes": modes, "depart_at": depart.isoformat(), "window_minutes": window, "limit_minutes": limit,
        "rows": len(df), "without_route": {m: int(df.loc[df["mode"] == m, "minutes"].isna().sum()) for m in modes},
        "origins_without_scheduled_stop": sum(not v for v in near.values()) if near else None,
        "limits": LIMITS,
    }
    folder.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path, index=False)
    note.write_text(json.dumps(manifest, indent=2))
    return path, manifest


def add_parser(sub) -> None:
    p = sub.add_parser("travel-times", help="compute travel times between places from downloaded road and timetable "
                                            "files")
    p.add_argument("--osm", type=Path, required=True, help="OpenStreetMap extract (.osm.pbf)")
    p.add_argument("--gtfs", type=Path, nargs="*", default=[], help="timetables (GTFS zip), needed for transit")
    p.add_argument("--origins", type=Path, required=True, help="CSV: id, and latitude and longitude unless id is an "
                                                               "H3 cell")
    p.add_argument("--destinations", type=Path, required=True, help="CSV with the same columns")
    p.add_argument("--mode", nargs="+", choices=MODES, default=["walk"])
    p.add_argument("--depart", type=datetime.fromisoformat, required=True, help="local time, such as 2026-12-01T07:00")
    p.add_argument("--window", type=int, default=60, help="minutes after --depart; the result is the median")
    p.add_argument("--limit", type=int, default=120, help="longest trip in minutes")


def run(args) -> int:
    try:
        path, manifest = matrix(args.osm, args.gtfs, read_points(args.origins), read_points(args.destinations),
                                args.mode, args.depart, args.window, args.limit)
    except (ValueError, RuntimeError, OSError, zipfile.BadZipFile) as e:
        print(f"FAIL  {e}")
        return 1
    print(f"ok  {manifest['rows']} rows in {path}")
    for mode, n in manifest["without_route"].items():
        print(f"    {mode}: {n} pairs without a route within {manifest['limit_minutes']} minutes")
    for line in manifest["limits"]:
        print(f"    {line}")
    return 0
