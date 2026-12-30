"""Collects the evidence for a resolved query (touchpoint F). No model is called here.

Once a query is resolved, what to read follows from its places and topics, so code reads it. The
same query always gives the same claims, and nothing a model or a web page says can change them.

Candidate sources are unverified. They are kept in their own list and never reach the claims, the
graph path or the summary.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

import duckdb

from ai.query.schema import QueryResult
from pi_platform.claims.store import get_claims
from pi_platform.config import taxonomy_path
from pi_platform.coverage.store import CoverageResult, check_all
from pi_platform.gazetteer.store import PLACE_TABLE
from pi_platform.graph.walk import walk_graph
from pi_platform.taxonomy.schema import load_taxonomy

State = Literal["covered", "partly_covered", "preview", "not_covered", "needs_place"]

MONEY = "municipal_spending"
EDGES = ("LOCATED_IN", "MEASURES", "DERIVED_FROM", "REPORTS_ON", "PUBLISHED_BY", "CONTRADICTS")
DEPTH = 3
NO_FINDINGS = "no findings for this period"
UNKNOWN_TOPIC = "we have no topic for these words yet"
MAX_NEAREST = 5
OPEN = ("candidate", "in_review")


@dataclass(frozen=True)
class Step:
    """One read, kept so the reader can see how the result was put together."""

    tool: str
    arguments: dict[str, Any]
    returned: int


@dataclass
class Evidence:
    state: State
    coverage: list[CoverageResult] = field(default_factory=list)
    claims: list[dict[str, Any]] = field(default_factory=list)
    candidates: list[dict[str, Any]] = field(default_factory=list)  # unverified, never merged with claims
    nodes: list[dict[str, Any]] = field(default_factory=list)
    edges: list[dict[str, Any]] = field(default_factory=list)
    nearest: list[CoverageResult] = field(default_factory=list)
    reason: str | None = None
    steps: list[Step] = field(default_factory=list)

    @property
    def conflicts(self) -> list[dict[str, Any]]:
        return [e for e in self.edges if e["edge_type"] == "CONTRADICTS"]


def has_table(con: duckdb.DuckDBPyConnection, schema: str, table: str) -> bool:
    return bool(con.execute(
        "select count(*) from information_schema.tables where table_schema = ? and table_name = ?", [schema, table]
    ).fetchone()[0])


def _areas(con: duckdb.DuckDBPyConnection, place_ids: list[str]) -> dict[str, set[str] | None]:
    """The places whose claims speak for each asked place. None means every ward (the municipality)."""
    rows = con.execute(
        f"select place_id, place_type, parent_ids from {PLACE_TABLE} where list_contains(?::varchar[], place_id)",
        [place_ids],
    ).fetchall()
    return {
        pid: None if kind == "municipality" else {pid} | {p for p in parents or [] if ":ward:" in p}
        for pid, kind, parents in rows
    }


def _claims_for(claims: list[dict[str, Any]], domains: set[str], area: set[str] | None, period) -> list[dict]:
    def fits(c: dict[str, Any]) -> bool:
        at, when = (c["geography"] or {}).get("place_id"), c["period"]
        here = at is not None if area is None else at in area
        dated = period is None or (when and when["start"] <= period[1] and when["end"] >= period[0])
        return c["domain"] in domains and here and bool(dated)

    return [c for c in claims if fits(c)]


def open_candidates(con, topics: list[str], places: list[str]) -> list[dict[str, Any]]:
    """Sources found by earlier searches for the same topic and place. Never the snapshot or the query text."""
    if not has_table(con, "candidates", "candidate_source"):
        return []
    # The API only reads, so it may meet a store from before titles were kept.
    titled = con.execute("""select count(*) from information_schema.columns where table_schema = 'candidates'
                            and table_name = 'candidate_source' and column_name = 'title'""").fetchone()[0]
    cur = con.execute(
        f"""select candidate_id, url, {'title' if titled else 'null as title'}, publisher, status, first_found_at
           from candidates.candidate_source s
           where list_contains(?::varchar[], status) and exists (
               select 1 from candidates.candidate_query q where q.candidate_id = s.candidate_id
                 and list_contains(?::varchar[], q.resolved_topic)
                 and (q.resolved_place is null or list_contains(?::varchar[], q.resolved_place)))
           order by request_count desc, candidate_id""",
        [list(OPEN), topics, places],
    )
    names = [d[0] for d in cur.description]
    return [dict(zip(names, row, strict=True)) for row in cur.fetchall()]


def _path(con, places: list[str], topics: list[str], claims: list[dict]) -> tuple[list[dict], list[dict]]:
    """The part of the graph that links the asked places and topics to the claims shown, and nothing else."""
    if not claims or not has_table(con, "graph", "graph_node"):
        return [], []
    ids = {f"Claim:{c['claim_id']}" for c in claims}
    asked = {f"Place:{p}" for p in places} | {f"Topic:{t}" for t in topics}
    known = {r[0] for r in con.execute(
        "select node_id from graph.graph_node where list_contains(?::varchar[], node_id)", [sorted(ids | asked)]
    ).fetchall()}
    walk = walk_graph(con, known, EDGES, DEPTH)
    areas = {f"Place:{(c['geography'] or {}).get('place_id')}" for c in claims}
    sources = {f"Source:{s}" for c in claims for e in c["evidence"] for s in e["source_ids"]}
    keep = (ids | asked | areas | sources) & {n["node_id"] for n in walk.nodes}
    keep |= {e["src_id"] for e in walk.edges if e["edge_type"] == "MEASURES" and e["dst_id"] in asked}
    keep |= {e["dst_id"] for e in walk.edges if e["edge_type"] == "PUBLISHED_BY" and e["src_id"] in sources}
    keep |= {x for e in walk.edges if e["edge_type"] == "CONTRADICTS" and keep & {e["src_id"], e["dst_id"]}
             for x in (e["src_id"], e["dst_id"])}
    return (
        [n for n in walk.nodes if n["node_id"] in keep],
        [e for e in walk.edges if e["src_id"] in keep and e["dst_id"] in keep],
    )


def _nearest(con, results: list[CoverageResult], topics: list[str], places: list[str]) -> list[CoverageResult]:
    """The closest things we do cover: other topics here, then this topic nearby, then this topic anywhere."""
    asked = {(t, p) for t in topics for p in places}
    near = {a for area in _areas(con, places).values() if area for a in area}

    def rank(r: CoverageResult) -> tuple:
        return (r.place_id not in places, r.place_id not in near, r.topic_id not in topics, r.place_id, r.topic_id)

    found = [r for r in results if r.covered and (r.topic_id, r.place_id) not in asked
             and (r.place_id in places or r.topic_id in topics)]
    return sorted(found, key=rank)[:MAX_NEAREST]


def assemble(
    con: duckdb.DuckDBPyConnection, query: QueryResult, *, preview: bool = False,
    coverage: list[CoverageResult] | None = None,
) -> Evidence:
    """`coverage` is the result of `check_all`; pass it when the warehouse does not change between calls.

    `preview` also shows claims that are not covered yet, for local work. Never use it in public.
    """
    if query.status != "resolved":
        return Evidence(state=query.status, reason=query.message)
    taxonomy = load_taxonomy(taxonomy_path())
    places = query.place_ids
    if not query.topics and query.unresolved_topics:
        return Evidence("not_covered", reason=f"{UNKNOWN_TOPIC}: {', '.join(query.unresolved_topics)}")
    topics = list(query.topics) or sorted(taxonomy.by_id())
    # What was spent on water is a question about spending. Fault reports do not answer it.
    if query.intent == "money" and MONEY in topics:
        topics = [MONEY]

    coverage = coverage if coverage is not None else check_all(con)
    pairs = [r for r in coverage if r.topic_id in topics and r.place_id in places]
    out = Evidence("not_covered", coverage=pairs)
    out.steps.append(Step("check_coverage", {"topics": topics, "places": places}, len(pairs)))

    everything = get_claims(con) if has_table(con, "claims", "claim") else []
    areas = _areas(con, places)
    # A claim belongs to a topic when the topic has an indicator in the claim's topic pack.
    packs = {t: {i.indicator_contract.split("/")[0] for i in taxonomy.topic_indicators if i.topic_id == t}
             for t in topics}
    found: dict[int, dict[str, Any]] = {}
    answered = 0
    for pair in pairs:
        if not pair.covered and not preview:
            continue
        hits = _claims_for(everything, packs[pair.topic_id], areas[pair.place_id], query.period)
        answered += bool(hits)
        found |= {c["claim_id"]: c for c in hits}
    out.claims = [found[k] for k in sorted(found)]
    out.steps.append(Step(
        "get_claims", {"topics": topics, "places": places, "period": query.period or "latest"}, len(out.claims)))

    out.candidates = open_candidates(con, topics, places)
    out.steps.append(Step("get_candidates", {"topics": topics, "places": places}, len(out.candidates)))

    if out.claims:
        out.nodes, out.edges = _path(con, places, topics, out.claims)
        out.steps.append(Step("walk_graph", {"edge_types": list(EDGES), "max_depth": DEPTH}, len(out.nodes)))
        shown = [r for r in pairs if r.covered]
        # A search that names no topic asks for whatever we have, so the topics we lack are not a gap in it.
        complete = answered == len(pairs) or not query.topics
        out.state = "preview" if not shown else "covered" if complete else "partly_covered"
    else:
        any_covered = any(r.covered for r in pairs)
        out.reason = NO_FINDINGS if any_covered else "; ".join(dict.fromkeys(m for r in pairs for m in r.missing))
        out.nearest = _nearest(con, coverage, topics, places)
    return out
