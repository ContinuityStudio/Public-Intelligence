"""Coverage bar and coverage requests (PLT-22)."""

from __future__ import annotations

import shutil

import duckdb
import pytest
import yaml

from pi_platform import cli
from pi_platform.claims.observations import build as build_claims
from pi_platform.config import domains_dir
from pi_platform.coverage import store
from pi_platform.coverage.store import CoverageError, check_all, clean_query, log_request, request_counts
from pi_platform.graph.build import build as build_graph
from pi_platform.registry.loader import load_registry

WARD, CITY, WATER = "cct:ward:2026:061", "cct:municipality:cape_town", "water_and_sanitation"
KOMMETJIE, SEA_POINT = "cct:suburb:5558235", "cct:suburb:5557999"


@pytest.fixture
def con(fixture_warehouse, tmp_path):
    with duckdb.connect(str(fixture_warehouse.copy(tmp_path / "wh.duckdb"))) as c:
        yield c


@pytest.fixture
def pack(tmp_path, monkeypatch):
    """A copy of the topic packs in which the contract is published and every gate is signed."""
    root = tmp_path / "domains"
    shutil.copytree(domains_dir(), root)
    contract = root / "infrastructure/contracts/water_fault_reports.v1.yaml"
    contract.write_text(contract.read_text().replace("status: draft", "status: published"))
    question = root / "infrastructure/question.yaml"
    doc = yaml.safe_load(question.read_text())
    for gate in doc["gates"].values():
        gate["status"] = "pass"
    doc["gates"]["data"]["signed_by"] = doc["gates"]["method"]["domain_reviewer"] = "test"
    question.write_text(yaml.safe_dump(doc))
    monkeypatch.setenv("PI_DOMAINS_DIR", str(root))
    return root / "infrastructure"


@pytest.fixture
def ready(con, pack):
    """Everything in place for ward 61: a year of visible months, claims and the graph."""
    con.execute("""insert into pub.water_fault_reports by name
        select * exclude (m) replace (
            cast(m as date) as month, false as is_provisional, false as suppressed, 9 as reports)
        from (select * from pub.water_fault_reports where ward_2026 = '061' limit 1),
             generate_series(date '2023-01-01', date '2023-12-01', interval 1 month) t(m)""")
    build_claims(con, "infrastructure", "t", list(load_registry()))
    build_graph(con)
    return con


def missing(con, place=WARD, topic=WATER):
    [r] = check_all(con, place_id=place, topic_id=topic)
    assert r.covered == (r.missing == [])
    return r.missing


def test_covered_when_every_condition_is_met(ready):
    assert missing(ready) == []
    assert missing(ready, CITY) == []
    assert missing(ready, KOMMETJIE) == []  # lies in ward 61


def test_a_suburb_needs_every_ward_it_lies_in(ready):
    ready.execute("""update harm.harm_gazetteer_place
        set parent_ids = ['cct:ward:2026:061', 'cct:ward:2026:010', 'cct:municipality:cape_town']
        where place_id = ?""", [KOMMETJIE])
    assert missing(ready, KOMMETJIE) == [store.NO_HISTORY]
    assert store.NO_HISTORY in missing(ready, SEA_POINT)  # its ward is not in the fixture


def test_history_is_needed(ready):
    ready.execute("delete from pub.water_fault_reports where month = '2023-12-01'")
    assert missing(ready) == [store.NO_HISTORY]


@pytest.mark.parametrize("edge", ["MEASURES", "REPORTS_ON"])
def test_graph_links_are_needed(ready, edge):
    ready.execute("delete from graph.graph_edge where edge_type = ?", [edge])
    assert missing(ready) == [store.NOT_IN_GRAPH]


def test_claims_are_needed(ready):
    ready.execute("delete from claims.claim_evidence")
    ready.execute("delete from claims.claim")
    assert missing(ready) == [store.NO_CLAIMS]


def test_the_epistemic_status_must_be_right(ready):
    ready.execute("update claims.claim_evidence set evidence_kind = 'verified_record'")
    assert missing(ready) == [store.BAD_STATUS]


def test_gates_are_needed(ready, pack):
    path = pack / "question.yaml"
    path.write_text(path.read_text().replace("status: pass", "status: pending", 1))
    assert missing(ready) == [store.GATES]


def test_the_methods_page_is_needed(ready, pack):
    (pack / "methods.md").unlink()
    assert missing(ready) == [store.METHODS]


def test_a_published_indicator_is_needed(ready):
    assert missing(ready, topic="electricity") == [store.NO_INDICATOR]


def test_nothing_is_covered_while_the_real_contract_is_a_draft(con):
    build_graph(con)
    results = check_all(con)
    assert results and not any(r.covered for r in results)
    assert {m for r in results for m in r.missing} == {store.NO_INDICATOR}


def test_requests_are_counted_per_place_and_topic(con):
    assert request_counts(con) == []
    for query, place, topic, notify in (
        ("water ward 61", WARD, WATER, False),
        ("no water in 61", WARD, WATER, True),
        ("clinic hours", None, None, False),
    ):
        log_request(con, query, place, topic, notify)
    assert request_counts(con) == [
        {"place_id": WARD, "topic_id": WATER, "requests": 2, "notify": 1},
        {"place_id": None, "topic_id": None, "requests": 1, "notify": 0},
    ]


def test_no_personal_data_is_stored(con):
    log_request(con, "no water, mail a.person@example.org or 082 555 0100, 12 Long Street", WARD, WATER)
    cols = [r[0] for r in con.execute("describe coverage.coverage_request").fetchall()]
    assert cols == ["place_id", "topic_id", "query_text", "asked_at", "notify"]
    text = con.execute("select query_text from coverage.coverage_request").fetchone()[0]
    assert text == "no water, mail [email] or [number], [address]"
    assert clean_query("water in ward 61 in 2025 and 2026") == "water in ward 61 in 2025 and 2026"
    assert len(clean_query("x" * 999)) == store.MAX_QUERY


def test_unknown_ids_and_empty_queries_are_rejected(con):
    for args in (("  ",), ("q", "nowhere"), ("q", None, "nothing")):
        with pytest.raises(CoverageError):
            log_request(con, *args)
    with pytest.raises(CoverageError):
        check_all(con, topic_id="nothing")


def test_cli(fixture_warehouse, tmp_path, capsys):
    path = fixture_warehouse.copy(tmp_path / "wh.duckdb")
    assert cli.main(["coverage", "--topic", WATER, "--warehouse", str(path)]) == 0
    out = capsys.readouterr().out
    assert "0 of 55 topic and place pairs are covered" in out and store.NO_INDICATOR in out
