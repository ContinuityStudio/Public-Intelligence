"""Deterministic graph walk (PLT-20). No AI: the same graph and arguments give the same result."""

from __future__ import annotations

import json
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

import duckdb

from pi_platform.graph.build import GraphError, has_evidence

# Followed from child to parent only. Going down from a municipality would pull in every other
# ward, and none of them is evidence about the ward that was asked for.
UP_ONLY = {"LOCATED_IN"}


@dataclass
class WalkResult:
    nodes: list[dict[str, Any]]  # each with `depth`, the number of steps from a start node
    edges: list[dict[str, Any]]  # each with its `evidence` and `origin`

    def ids(self, node_type: str) -> list[str]:
        return [n["node_id"] for n in self.nodes if n["node_type"] == node_type]


def walk_graph(
    con: duckdb.DuckDBPyConnection,
    start_nodes: Iterable[str],
    edge_types: Iterable[str],
    max_depth: int,
) -> WalkResult:
    """Every node within `max_depth` steps of a start node, and the edges used to reach them.

    Edges are followed both ways, except the ones in UP_ONLY. An edge without evidence is never
    followed and never returned. Nodes are ordered by depth, then id; edges by source, type, target.
    """
    if max_depth < 0:
        raise ValueError("max_depth must be 0 or more")
    start, kinds = sorted(set(start_nodes)), sorted(set(edge_types))
    nodes = {
        r[0]: {"node_id": r[0], "node_type": r[1], "label": r[2], "props": r[3], "origin": r[4]}
        for r in con.execute("select node_id, node_type, label, props, origin from graph.graph_node").fetchall()
    }
    if missing := [s for s in start if s not in nodes]:
        raise GraphError(f"start nodes not in the graph: {', '.join(missing)}")

    steps: dict[str, list[tuple[str, dict[str, Any]]]] = defaultdict(list)
    for src, dst, kind, evidence, origin in con.execute(
        """select src_id, dst_id, edge_type, evidence, origin from graph.graph_edge
           where list_contains(?::varchar[], edge_type) order by src_id, edge_type, dst_id""",
        [kinds],
    ).fetchall():
        edge = {"src_id": src, "edge_type": kind, "dst_id": dst, "evidence": evidence, "origin": origin}
        steps[src].append((dst, edge))
        if kind not in UP_ONLY:
            steps[dst].append((src, edge))

    depth, used, frontier = dict.fromkeys(start, 0), {}, start
    for level in range(1, max_depth + 1):
        reached = set()
        for node in frontier:
            for other, edge in steps[node]:
                # Read the JSON only of edges that the walk reaches: the whole graph has tens of thousands.
                if isinstance(edge["evidence"], str):
                    edge["evidence"] = json.loads(edge["evidence"])
                if not has_evidence(edge["evidence"]):
                    continue
                used[(edge["src_id"], edge["edge_type"], edge["dst_id"])] = edge
                if other not in depth:
                    depth[other] = level
                    reached.add(other)
        frontier = sorted(reached)
    return WalkResult(
        nodes=[{**nodes[n], "props": json.loads(nodes[n]["props"]), "depth": d}
               for n, d in sorted(depth.items(), key=lambda kv: (kv[1], kv[0]))],
        edges=[used[k] for k in sorted(used)],
    )
