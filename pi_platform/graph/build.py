"""Builds graph.graph_node and graph.graph_edge from what the platform already holds (PLT-19).

Generated: places (gazetteer), topics (taxonomy), sources (registry), indicators (contracts) and
claims (claims store). Curated: institutions, responsibilities and source coverage, in
graph/curated/*.yaml. The graph links and never computes: it holds no number that is not in a mart
or a claim. Each build replaces both tables, and the same inputs always give the same graph.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import duckdb
import yaml
from pydantic import BaseModel, ConfigDict, Field

from pi_platform.claims.store import get_claims
from pi_platform.config import domains_dir, graph_curated_dir, taxonomy_path
from pi_platform.contracts.schema import load_contracts
from pi_platform.registry.loader import load_registry
from pi_platform.taxonomy.schema import load_taxonomy

DDL = """
create schema if not exists graph;
create or replace table graph.graph_node (
    node_id     varchar primary key,
    node_type   varchar not null,
    label       varchar not null,
    props       json not null,
    origin      varchar not null check (origin in ('generated', 'curated'))
);
create or replace table graph.graph_edge (
    src_id      varchar not null,
    dst_id      varchar not null,
    edge_type   varchar not null,
    props       json not null,
    origin      varchar not null check (origin in ('generated', 'curated')),
    evidence    json,
    primary key (src_id, dst_id, edge_type)
);
"""


class GraphError(ValueError):
    """The inputs do not form a valid graph. Nothing was written."""


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Responsibility(_Strict):
    topic_id: str
    evidence: str = Field(min_length=1)


class Institution(_Strict):
    id: str
    label: str
    publisher_names: list[str] = Field(default_factory=list)
    responsible_for: list[Responsibility] = Field(default_factory=list)


class SourceCoverage(_Strict):
    source_id: str
    topics: list[str]
    place_id: str
    evidence: str = Field(min_length=1)


class Curated(_Strict):
    version: int
    institutions: list[Institution] = Field(default_factory=list)
    source_coverage: list[SourceCoverage] = Field(default_factory=list)


@dataclass
class Graph:
    nodes: dict[str, tuple] = field(default_factory=dict)
    edges: dict[tuple[str, str, str], tuple] = field(default_factory=dict)

    def node(self, node_type: str, key: Any, label: str, origin: str = "generated", **props: Any) -> str:
        node_id = f"{node_type}:{key}"
        if node_id in self.nodes:
            raise GraphError(f"node '{node_id}' is defined twice")
        self.nodes[node_id] = (node_id, node_type, label, _json(props), origin)
        return node_id

    def edge(self, src: str, edge_type: str, dst: str, evidence: dict[str, Any], origin: str = "generated") -> None:
        self.edges[(src, dst, edge_type)] = (src, dst, edge_type, "{}", origin, _json(evidence))

    def errors(self) -> list[str]:
        out = []
        for (src, dst, kind), row in sorted(self.edges.items()):
            out += [f"edge {src} {kind} {dst}: node '{n}' does not exist" for n in (src, dst) if n not in self.nodes]
            if not has_evidence(json.loads(row[5])):
                out.append(f"edge {src} {kind} {dst} has no evidence")
        return out


def has_evidence(evidence: dict[str, Any] | None) -> bool:
    """An edge is backed by registered sources or by a reference that a reader can check."""
    return bool(evidence) and bool(evidence.get("source_ids") or evidence.get("reference"))


def load_curated(folder: Path | None = None) -> Curated:
    merged = Curated(version=1)
    for path in sorted((folder or graph_curated_dir()).glob("*.yaml")):
        part = Curated.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
        merged.institutions += part.institutions
        merged.source_coverage += part.source_coverage
    return merged


def collect(con: duckdb.DuckDBPyConnection, curated: Curated | None = None) -> Graph:
    g, curated = Graph(), curated or load_curated()
    registry, taxonomy = load_registry(), load_taxonomy(taxonomy_path())

    for t in taxonomy.topics:
        g.node("Topic", t.topic_id, t.label, topic_pack=t.topic_pack)
    for sid, spec in sorted(registry.items()):
        g.node("Source", sid, spec.title, licence=spec.licence, evidence_kind=spec.evidence_kind)

    publishers: dict[str, str] = {}
    for inst in curated.institutions:
        node = g.node("Institution", inst.id, inst.label, "curated")
        publishers |= dict.fromkeys(inst.publisher_names, node)
        for r in inst.responsible_for:
            g.edge(node, "RESPONSIBLE_FOR", f"Topic:{r.topic_id}", {"reference": r.evidence}, "curated")
    for sid, spec in sorted(registry.items()):
        if spec.publisher not in publishers:
            raise GraphError(f"source '{sid}': publisher '{spec.publisher}' is not in graph/curated/")
        g.edge(f"Source:{sid}", "PUBLISHED_BY", publishers[spec.publisher], {"source_ids": [sid]})
    for c in curated.source_coverage:
        evidence = {"source_ids": [c.source_id], "reference": c.evidence}
        for target in [f"Topic:{t}" for t in c.topics] + [f"Place:{c.place_id}"]:
            g.edge(f"Source:{c.source_id}", "REPORTS_ON", target, evidence, "curated")

    for place_id, place_type, name, parents, source_ids, run_id in con.execute(
        """select place_id, place_type, canonical_name, parent_ids, source_ids, _transform_run_id
           from harm.harm_gazetteer_place order by place_id"""
    ).fetchall():
        g.node("Place", place_id, name, place_type=place_type)
        for parent in parents:
            g.edge(f"Place:{place_id}", "LOCATED_IN", f"Place:{parent}",
                   {"source_ids": source_ids, "transform_run_id": run_id})

    tables = _indicators(g, taxonomy)
    _claims(g, con, tables)
    return g


def _indicators(g: Graph, taxonomy) -> dict[str, str]:
    """Contract tables -> Indicator node, for contracts that are not drafts."""
    tables: dict[str, str] = {}
    for key, spec in sorted(load_contracts(domains_dir()).items()):
        if spec.status == "draft":
            continue
        pack = key.split("/", 1)[0]
        ref = f"domains/{pack}/contracts/{spec.name}.v{spec.version}.yaml"
        node = g.node("Indicator", f"{pack}/{spec.name}.v{spec.version}", spec.name.replace("_", " ").capitalize(),
                      definition=spec.definition, status=spec.status)
        tables[spec.table] = node
        question = yaml.safe_load((domains_dir() / pack / "question.yaml").read_text(encoding="utf-8"))
        for sid in question.get("sources") or []:
            g.edge(node, "DERIVED_FROM", f"Source:{sid}", {"source_ids": [sid], "reference": ref})
    for link in taxonomy.topic_indicators:
        node = f"Indicator:{link.indicator_contract}.v{link.version}"
        if node in g.nodes:
            g.edge(node, "MEASURES", f"Topic:{link.topic_id}", {"reference": "taxonomy/topics.yaml"})
    return tables


def _claims(g: Graph, con: duckdb.DuckDBPyConnection, tables: dict[str, str]) -> None:
    if not con.execute(
        "select count(*) from information_schema.tables where table_schema = 'claims' and table_name = 'claim'"
    ).fetchone()[0]:
        return
    for c in get_claims(con):
        node = g.node("Claim", c["claim_id"], c["text"], level=c["level"], epistemic=c["epistemic"], domain=c["domain"])
        for e in c["evidence"]:
            evidence = {"source_ids": e["source_ids"], "transform_run_id": e["transform_run_id"]}
            for sid in e["source_ids"]:
                g.edge(node, "DERIVED_FROM", f"Source:{sid}", evidence)
            if e["mart_table"] in tables:
                g.edge(node, "DERIVED_FROM", tables[e["mart_table"]], evidence)
        if place_id := (c["geography"] or {}).get("place_id"):
            sources = sorted({s for e in c["evidence"] for s in e["source_ids"]})
            g.edge(node, "REPORTS_ON", f"Place:{place_id}", {"source_ids": sources})


def build(con: duckdb.DuckDBPyConnection, curated: Curated | None = None) -> tuple[int, int]:
    """Replaces the graph and returns (nodes, edges). An invalid graph is never written."""
    g = collect(con, curated)
    if errors := g.errors():
        raise GraphError("; ".join(errors))
    con.execute("begin")
    try:
        con.execute(DDL)
        con.executemany("insert into graph.graph_node values (?, ?, ?, ?, ?)", [g.nodes[k] for k in sorted(g.nodes)])
        con.executemany("insert into graph.graph_edge values (?, ?, ?, ?, ?, ?)", [g.edges[k] for k in sorted(g.edges)])
        con.execute("commit")
    except Exception:
        con.execute("rollback")
        raise
    return len(g.nodes), len(g.edges)


def _json(value: dict[str, Any]) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, default=str)
