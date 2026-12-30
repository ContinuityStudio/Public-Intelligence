"""Suggestions for the search field (PLT-30)."""

from __future__ import annotations

import logging
import time

import duckdb
import pytest
from conftest import cover_ward_61, publish_pack
from fastapi.testclient import TestClient

from pi_platform.config import taxonomy_path
from pi_platform.gazetteer.store import build as build_gazetteer
from pi_platform.gazetteer.suggest import build_index
from pi_platform.taxonomy.schema import load_taxonomy
from serving.api.app import create_app
from serving.api.privacy import NoPersonalLog

CITY = 900  # places in the real gazetteer: 118 wards, 778 suburbs and the city


@pytest.fixture(scope="module")
def api(fixture_warehouse, tmp_path_factory):
    root = tmp_path_factory.mktemp("suggest")
    path = fixture_warehouse.copy(root / "wh.duckdb")
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("PI_DOMAINS_DIR", str(publish_pack(root / "domains").parent))
        with duckdb.connect(str(path)) as con:
            cover_ward_61(con)
            build_gazetteer(con)
        with TestClient(create_app(str(path), preview=False)) as client:
            yield client


def _get(api, q, **params):
    res = api.get("/suggestions", params={"q": q, **params})
    assert res.status_code == 200, res.text
    return res.json()


def _names(body):
    return [p["place"]["name"] for p in body["places"]]


def test_a_place_shows_its_type_and_wards(api):
    [kommetjie] = _get(api, "komm")["places"]
    assert kommetjie["place"]["name"] == "Kommetjie" and kommetjie["place"]["place_type"] == "suburb"
    assert kommetjie["wards"] == ["Ward 61"]
    assert _get(api, "ward 61")["places"][0] == {
        "place": {"place_id": "cct:ward:2026:061", "place_type": "ward", "name": "Ward 61"}, "wards": [],
        "path": "/water/ward-61/"}


@pytest.mark.parametrize("typed", ["WARD61", "wyk 61", "61", "  ward  61 "])
def test_other_ways_to_type_a_ward(api, typed):
    assert _names(_get(api, typed))[0] == "Ward 61"


def test_a_later_word_matches_but_the_middle_of_a_word_does_not(api):
    assert "City of Cape Town" in _names(_get(api, "town"))
    assert _get(api, "ommetjie") == {"places": [], "topics": []}


def test_topics_say_whether_they_are_covered(api):
    [water] = _get(api, "burst pi")["topics"]
    assert water == {"topic": {"topic_id": "water_and_sanitation", "label": "Water and sanitation"}, "covered": True,
                     "path": "/explore/"}
    assert _get(api, "electr")["topics"][0]["covered"] is False


def test_limit_and_bad_input(api):
    assert len(_get(api, "ward", limit=2)["places"]) == 2
    assert _get(api, "!!") == {"places": [], "topics": []}
    for params in ({"q": ""}, {"q": "x" * 101}, {}, {"q": "a", "limit": 0}):
        assert api.get("/suggestions", params=params).status_code == 422


def test_what_people_type_is_not_kept(api):
    res = api.get("/suggestions", params={"q": "ward 61"})
    assert res.headers["cache-control"] == "no-store"
    line = logging.LogRecord("uvicorn.access", logging.INFO, "", 0, '%s - "%s %s HTTP/%s" %d',
                             ("203.0.113.9:1234", "GET", "/suggestions?q=my%20street", "1.1", 200), None)
    assert NoPersonalLog().filter(line)
    assert line.getMessage() == '- - "GET /suggestions HTTP/1.1" 200'
    assert any(isinstance(f, NoPersonalLog) for f in logging.getLogger("uvicorn.access").filters)


def test_full_gazetteer_is_fast(api):
    """As many places as the real city. The limit is 100 ms; this leaves room for a slow machine."""
    index = build_index_of(CITY)
    start = time.perf_counter()
    for typed in ("w", "ward 1", "suburb 77", "nothing here", "b"):
        index.find_places(typed, 8)
        index.find_topics(typed, 8)
    assert (time.perf_counter() - start) / 5 < 0.1


def build_index_of(size: int):
    with duckdb.connect() as con:
        con.execute("create schema harm; create schema gazetteer")
        con.execute(f"""create table harm.harm_gazetteer_place as
            select 'p' || i as place_id, if(i < 118, 'ward', 'suburb') as place_type,
                   if(i < 118, 'Ward ' || i, 'Suburb ' || i || ' Bay') as canonical_name,
                   if(i < 118, [], ['p' || (i % 118)]) as parent_ids from range({size}) t(i)""")
        con.execute("""create table gazetteer.gazetteer_alias as
            select lower(canonical_name) || ' ' || k as alias_norm, place_id
            from harm.harm_gazetteer_place, range(3) r(k)""")
        return build_index(con, load_taxonomy(taxonomy_path()).topics)


def test_same_name_twice_is_told_apart_by_ward():
    with duckdb.connect() as con:
        con.execute("create schema harm; create schema gazetteer")
        con.execute("""create table harm.harm_gazetteer_place as select * from (values
            ('w1', 'ward', 'Ward 1', []::varchar[]), ('w2', 'ward', 'Ward 2', []),
            ('a', 'suburb', 'Rosebank', ['w1']), ('b', 'suburb', 'Rosebank', ['w2']))
            t(place_id, place_type, canonical_name, parent_ids)""")
        con.execute("create table gazetteer.gazetteer_alias (alias_norm varchar, place_id varchar)")
        found = build_index(con, []).find_places("rose", 8)
    assert [(p.name, p.wards) for p in found] == [("Rosebank", ("Ward 1",)), ("Rosebank", ("Ward 2",))]


def test_without_a_gazetteer_the_server_says_so(fixture_warehouse, tmp_path):
    path = fixture_warehouse.copy(tmp_path / "wh.duckdb")
    with TestClient(create_app(str(path), preview=False)) as bare:
        assert bare.get("/suggestions", params={"q": "ward"}).status_code == 503
