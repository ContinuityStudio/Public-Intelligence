from __future__ import annotations

import os
import shutil
from pathlib import Path

import duckdb
import pytest
from dbt.cli.main import dbtRunner

from pi_platform import cli
from pi_platform.connectors.arcgis_rest import ArcGISRestConnector
from pi_platform.gazetteer.store import (
    ALIAS_TABLE,
    GazetteerError,
    Place,
    build,
    check_places,
    load_aliases,
    lookup,
    normalise,
)
from pi_platform.pipeline import fetch_source, stage_latest

DBT_DIR = Path(__file__).resolve().parent.parent / "transform"
MUNI = "cct:municipality:cape_town"


def _con_with_places(rows: list[tuple]) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("create schema harm")
    con.execute(
        """create table harm.harm_gazetteer_place (
            place_id varchar, place_type varchar, canonical_name varchar,
            parent_ids varchar[], unit_id varchar)"""
    )
    con.executemany("insert into harm.harm_gazetteer_place values (?, ?, ?, ?, ?)", rows)
    return con


def _base_rows() -> list[tuple]:
    return [
        (MUNI, "municipality", "City of Cape Town", [], "CPT"),
        ("cct:ward:2026:010", "ward", "Ward 10", [MUNI], "010"),
        ("cct:ward:2026:092", "ward", "Ward 92", [MUNI], "092"),
    ]


def _aliases(tmp_path: Path, body: str) -> Path:
    p = tmp_path / "aliases.yaml"
    p.write_text("version: 1\naliases:\n" + body, encoding="utf-8")
    return p


# --- normalisation ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "norm"),
    [
        ("  Cape   Town ", "cape town"),
        ("WARD10", "ward 10"),
        ("Ward-010", "ward 010"),
        ("Kaapstad!", "kaapstad"),
        ("Café", "cafe"),
    ],
)
def test_normalise(raw: str, norm: str):
    assert normalise(raw) == norm


# --- build and lookup on hand-made places -------------------------------------------


def test_lookup_resolves_canonical_names_aliases_and_ward_numbers(tmp_path):
    con = _con_with_places(_base_rows())
    build(con, _aliases(tmp_path, f"  - {{place_id: '{MUNI}', alias: Kaapstad, alias_kind: language, source: t}}\n"))
    assert [m.place_id for m in lookup(con, "city of cape town")] == [MUNI]
    assert [m.place_id for m in lookup(con, "KAAPSTAD")] == [MUNI]
    for text in ("Ward 10", "ward10", "ward 010", "Wyk 10"):
        assert [m.place_id for m in lookup(con, text)] == ["cct:ward:2026:010"], text


@pytest.mark.parametrize("text", ["Johannesburg", "Khayelitsh", "10", "ward 11", "", "   "])
def test_unknown_text_returns_no_match_never_a_guess(tmp_path, text):
    con = _con_with_places(_base_rows())
    build(con, _aliases(tmp_path, ""))
    assert lookup(con, text) == []


def test_shared_alias_returns_every_place(tmp_path):
    con = _con_with_places(_base_rows())
    body = (
        "  - {place_id: 'cct:ward:2026:010', alias: Shared, alias_kind: colloquial, source: t}\n"
        "  - {place_id: 'cct:ward:2026:092', alias: shared, alias_kind: colloquial, source: t}\n"
    )
    build(con, _aliases(tmp_path, body))
    assert [m.place_id for m in lookup(con, "shared")] == ["cct:ward:2026:010", "cct:ward:2026:092"]


def test_alias_for_unknown_place_fails_build(tmp_path):
    con = _con_with_places(_base_rows())
    with pytest.raises(GazetteerError, match="unknown place_id 'cct:suburb:khayelitsha'"):
        body = "  - {place_id: 'cct:suburb:khayelitsha', alias: K, alias_kind: spelling, source: t}\n"
        build(con, _aliases(tmp_path, body))


def test_duplicate_alias_fails_build(tmp_path):
    con = _con_with_places(_base_rows())
    body = (
        f"  - {{place_id: '{MUNI}', alias: Kaapstad, alias_kind: language, source: t}}\n"
        f"  - {{place_id: '{MUNI}', alias: ' kaapstad ', alias_kind: language, source: t}}\n"
    )
    with pytest.raises(GazetteerError, match="listed twice"):
        build(con, _aliases(tmp_path, body))


def test_bad_alias_kind_is_rejected(tmp_path):
    con = _con_with_places(_base_rows())
    with pytest.raises(GazetteerError, match="alias_kind"):
        build(con, _aliases(tmp_path, f"  - {{place_id: '{MUNI}', alias: X, alias_kind: nickname, source: t}}\n"))


@pytest.mark.parametrize("body", ["", "- just a list\n", "version: [\n"])
def test_unreadable_alias_file_is_a_gazetteer_error(tmp_path, body):
    path = tmp_path / "aliases.yaml"
    path.write_text(body, encoding="utf-8")
    with pytest.raises(GazetteerError, match="aliases.yaml"):
        load_aliases(path)


def test_non_numeric_ward_code_fails_build(tmp_path):
    con = _con_with_places([*_base_rows(), ("cct:ward:2026:10A", "ward", "Ward 10A", [MUNI], "10A")])
    with pytest.raises(GazetteerError, match="cct:ward:2026:10A"):
        build(con, _aliases(tmp_path, ""))


def test_missing_place_table_is_a_gazetteer_error(tmp_path):
    with pytest.raises(GazetteerError, match="run dbt first"):
        build(duckdb.connect(), _aliases(tmp_path, ""))


class _FailingInsert:
    """Wraps a connection and fails the bulk insert, as a full disk would."""

    def __init__(self, con: duckdb.DuckDBPyConnection):
        self._con = con

    def execute(self, *args, **kwargs):
        return self._con.execute(*args, **kwargs)

    def executemany(self, *args, **kwargs):
        raise duckdb.IOException("disk full")


def test_failed_build_keeps_the_previous_alias_table(tmp_path):
    con = _con_with_places(_base_rows())
    path = _aliases(tmp_path, "")
    assert build(con, path) == 6
    with pytest.raises(duckdb.IOException):
        build(_FailingInsert(con), path)
    assert con.execute(f"select count(*) from {ALIAS_TABLE}").fetchone()[0] == 6
    assert [m.place_id for m in lookup(con, "wyk 10")] == ["cct:ward:2026:010"]


def test_cli_missing_warehouse_fails_without_creating_it(tmp_path, capsys):
    db = tmp_path / "typo.duckdb"
    assert cli.main(["gazetteer", "build", "--warehouse", str(db)]) == 2
    assert not db.exists()
    assert "not found" in capsys.readouterr().err


def test_cli_warehouse_without_places_fails_cleanly(tmp_path, capsys):
    db = tmp_path / "empty.duckdb"
    duckdb.connect(str(db)).close()
    assert cli.main(["gazetteer", "build", "--warehouse", str(db)]) == 2
    assert "run dbt first" in capsys.readouterr().err


def test_lookup_before_build_says_so():
    con = _con_with_places(_base_rows())
    with pytest.raises(GazetteerError, match="pi gazetteer build"):
        lookup(con, "Ward 10")


def test_build_is_repeatable(tmp_path):
    con = _con_with_places(_base_rows())
    path = _aliases(tmp_path, "")
    assert build(con, path) == build(con, path)
    assert con.execute(f"select count(*) from {ALIAS_TABLE}").fetchone()[0] == 6  # 3 forms x 2 wards


# --- parent chains -------------------------------------------------------------------


def test_parent_chain_checks():
    ok = {
        MUNI: Place(MUNI, "municipality", "City of Cape Town", ()),
        "w": Place("w", "ward", "Ward 1", (MUNI,)),
        "s": Place("s", "suburb", "Somewhere", ("w",)),
    }
    assert check_places(ok) == []

    orphan = {**ok, "x": Place("x", "ward", "Ward 2", ("nope",))}
    assert check_places(orphan) == ["x: unknown parent 'nope'"]

    loop = {
        MUNI: ok[MUNI],
        "a": Place("a", "suburb", "A", ("b",)),
        "b": Place("b", "suburb", "B", ("a",)),
    }
    assert sorted(check_places(loop)) == [
        "a: parent chain does not reach a municipality",
        "b: parent chain does not reach a municipality",
    ]


def test_build_fails_on_broken_parent_chain(tmp_path):
    con = _con_with_places(_base_rows() + [("cct:ward:2026:999", "ward", "Ward 999", ["cct:nowhere"], "999")])
    with pytest.raises(GazetteerError, match="unknown parent"):
        build(con, _aliases(tmp_path, ""))


# --- the real alias file -------------------------------------------------------------


def test_repo_alias_file_is_valid_and_has_at_least_10_aliases():
    aliases = load_aliases()
    assert len(aliases) >= 10
    assert {a.place_id for a in aliases} == {MUNI}  # suburbs wait for SEED-04


# --- end to end: fixtures -> dbt -> gazetteer -> lookup ------------------------------


def test_fixture_wards_municipality_and_aliases_resolve(zones, fake_arcgis, monkeypatch, capsys):
    conn = ArcGISRestConnector(client=fake_arcgis.client(), backoff_s=0)
    for sid in ("cct_wards_2026", "cct_service_requests"):
        fetch_source(sid, connector=conn)
        stage_latest(sid)
    monkeypatch.chdir(DBT_DIR)
    os.environ["PI_GIT_SHA"] = "test"
    res = dbtRunner().invoke(
        ["build", "--profiles-dir", ".", "--target-path", str(zones["raw"].parent / "target"),
         "--select", "+harm_gazetteer_place", "--indirect-selection", "cautious"]
    )
    assert res.success, res.exception

    con = duckdb.connect(str(zones["warehouse"]))
    n = build(con)
    places = {r[0]: r for r in con.execute(
        "select place_id, place_type, parent_ids, source_ids from harm.harm_gazetteer_place").fetchall()}
    assert set(places) == {MUNI, "cct:ward:2026:010", "cct:ward:2026:043", "cct:ward:2026:061", "cct:ward:2026:092"}
    for pid, (_, ptype, parents, sources) in places.items():
        assert sources, pid
        assert parents == ([] if ptype == "municipality" else [MUNI]), pid

    # Ward numbers.
    for number in ("10", "43", "61", "92"):
        assert [m.place_id for m in lookup(con, f"Ward {number}")] == [f"cct:ward:2026:{int(number):03d}"]
    # The municipality and every reviewed alias.
    assert [m.place_id for m in lookup(con, "City of Cape Town")] == [MUNI]
    resolved = [a.alias for a in load_aliases() if [m.place_id for m in lookup(con, a.alias)] == [MUNI]]
    assert len(resolved) >= 10
    # Unknown text: no match.
    assert lookup(con, "Khayelitsha") == []  # a suburb: waits for SEED-04
    assert lookup(con, "Ward 116") == []  # not in the fixture
    assert n == 12 + 4 * 3
    con.execute("checkpoint")
    con.close()

    # CLI, read-only, on a copy: dbt's in-process connection still holds the original.
    copy = zones["raw"].parent / "copy.duckdb"
    shutil.copy(zones["warehouse"], copy)
    assert cli.main(["gazetteer", "lookup", "Kaapstad", "--warehouse", str(copy)]) == 0
    assert MUNI in capsys.readouterr().out
    assert cli.main(["gazetteer", "lookup", "Atlantis Ward", "--warehouse", str(copy)]) == 1
    assert "no match" in capsys.readouterr().out
