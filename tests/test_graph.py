"""Knowledge graph builder (PLT-19) and walk (PLT-20), on the fixture warehouse."""

from __future__ import annotations

import json

import duckdb
import pytest

from pi_platform import cli
from pi_platform.claims.store import Evidence, NewClaim, add_claim, create_schema
from pi_platform.graph.build import Curated, GraphError, build, load_curated
from pi_platform.graph.walk import walk_graph

WARD, CITY = "Place:cct:ward:2026:010", "Place:cct:municipality:cape_town"
WATER = "Topic:water_and_sanitation"
ALL = ["LOCATED_IN", "PUBLISHED_BY", "RESPONSIBLE_FOR", "REPORTS_ON", "MEASURES", "DERIVED_FROM"]


@pytest.fixture
def con(fixture_warehouse, tmp_path):
    with duckdb.connect(str(fixture_warehouse.copy(tmp_path / "wh.duckdb"))) as c:
        build(c)
        yield c


def _dump(con):
    return (con.execute("select * from graph.graph_node").fetchall(),
            con.execute("select * from graph.graph_edge").fetchall())


def test_build_has_the_required_nodes_and_edges(con):
    types = {t for (t,) in con.execute("select distinct node_type from graph.graph_node").fetchall()}
    kinds = {t for (t,) in con.execute("select distinct edge_type from graph.graph_edge").fetchall()}
    assert {"Place", "Topic", "Source", "Institution"} <= types
    assert {"LOCATED_IN", "PUBLISHED_BY", "RESPONSIBLE_FOR"} <= kinds
    parents = con.execute(
        "select dst_id from graph.graph_edge where edge_type = 'LOCATED_IN' and src_id = ?", [WARD]
    ).fetchall()
    assert parents == [(CITY,)]


def test_every_edge_has_evidence_and_both_ends(con):
    for evidence, in con.execute("select evidence from graph.graph_edge").fetchall():
        proof = json.loads(evidence)
        assert proof.get("source_ids") or proof.get("reference")
    assert con.execute("""select count(*) from graph.graph_edge e
        where e.src_id not in (select node_id from graph.graph_node)
           or e.dst_id not in (select node_id from graph.graph_node)""").fetchone()[0] == 0


def test_rebuilding_gives_the_same_graph(con):
    before = _dump(con)
    build(con)
    assert _dump(con) == before


def test_bad_curated_data_is_rejected_and_the_old_graph_stays(con):
    before, good = _dump(con), load_curated().model_dump()
    unknown_topic = json.loads(json.dumps(good))
    unknown_topic["institutions"][0]["responsible_for"][0]["topic_id"] = "nope"
    with pytest.raises(GraphError, match="'Topic:nope' does not exist"):
        build(con, Curated.model_validate(unknown_topic))
    with pytest.raises(GraphError, match="is not in graph/curated/"):
        build(con, Curated(version=1))
    assert _dump(con) == before


def test_claims_join_the_graph(con):
    create_schema(con)
    cid = add_claim(con, NewClaim(
        domain="infrastructure", release_tag="t", level="observation", statement="{n} reports", values={"n": 7},
        geography={"place_id": "cct:ward:2026:010"}, confidence="medium", limitations=["x"], author_type="machine",
        evidence=[Evidence(evidence_kind="reported", source_ids=["cct_service_requests"])],
    ), ["cct_service_requests"])
    build(con)
    near = walk_graph(con, [f"Claim:{cid}"], ALL, 1)
    assert [n["node_id"] for n in near.nodes[1:]] == [WARD, "Source:cct_service_requests"]


def test_walk_from_a_ward_and_water_finds_sources_and_institutions(con):
    res = walk_graph(con, [WARD, WATER], ALL, 2)
    assert "Source:cct_service_requests" in res.ids("Source")
    assert "Institution:city_of_cape_town" in res.ids("Institution")
    assert res.ids("Place") == [WARD, CITY]  # up to the municipality, never down to other wards
    assert all(e["evidence"] for e in res.edges)


def test_walk_respects_depth_and_edge_types(con):
    assert [n["node_id"] for n in walk_graph(con, [WARD], ALL, 0).nodes] == [WARD]
    one = walk_graph(con, [WARD], ALL, 1)
    assert {n["node_id"]: n["depth"] for n in one.nodes} == {WARD: 0, CITY: 1}
    only = walk_graph(con, [WARD, WATER], ["RESPONSIBLE_FOR"], 5)
    assert {e["edge_type"] for e in only.edges} == {"RESPONSIBLE_FOR"} and only.ids("Source") == []


def test_walk_never_uses_an_edge_without_evidence(con):
    for i, evidence in enumerate((None, "{}", '{"source_ids": []}')):
        con.execute("insert into graph.graph_node values (?, 'Topic', 'x', '{}', 'generated')", [f"Topic:x{i}"])
        con.execute("insert into graph.graph_edge values (?, ?, 'REPORTS_ON', '{}', 'generated', ?)",
                    [WARD, f"Topic:x{i}", evidence])
    assert walk_graph(con, [WARD], ALL, 3).ids("Topic") == walk_graph(con, [CITY], ALL, 2).ids("Topic")


def test_walk_order_is_stable(con):
    a, b = walk_graph(con, [WARD, WATER], ALL, 3), walk_graph(con, [WATER, WARD, WATER], reversed(ALL), 3)
    assert (a.nodes, a.edges) == (b.nodes, b.edges)
    assert a.nodes == sorted(a.nodes, key=lambda n: (n["depth"], n["node_id"]))


def test_walk_rejects_unknown_start_nodes(con):
    with pytest.raises(GraphError, match="Place:nowhere"):
        walk_graph(con, ["Place:nowhere"], ALL, 1)


def test_cli_builds_the_graph(fixture_warehouse, tmp_path, capsys):
    assert cli.main(["graph", "build", "--warehouse", str(tmp_path / "none.duckdb")]) == 2
    db = fixture_warehouse.copy(tmp_path / "wh.duckdb")
    assert cli.main(["graph", "build", "--warehouse", str(db)]) == 0
    assert "node(s)" in capsys.readouterr().out
