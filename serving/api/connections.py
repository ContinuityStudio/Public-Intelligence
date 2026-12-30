"""GET /connections: what a finding is linked to, and the proof for each link (PLT-28).

The links come from the knowledge graph. This module picks the part of the graph around one claim, or
around one place and topic, and puts each link in plain words. It never adds a link of its own.
"""

from __future__ import annotations

import re
from datetime import datetime
from functools import lru_cache
from typing import Any

from ai.agent.assemble import assemble, has_table, open_candidates
from ai.query.schema import PlaceOption, QueryResult, ResolvedPlace
from pi_platform.config import taxonomy_path
from pi_platform.coverage.store import CoverageResult
from pi_platform.graph.walk import WalkResult, walk_graph
from pi_platform.taxonomy.schema import load_taxonomy
from serving.api import models as m
from serving.api import screens as s
from serving.api.store import NotFound, Store

EDGES = ("CONTRADICTS", "DERIVED_FROM", "LOCATED_IN", "MEASURES", "PUBLISHED_BY", "REPORTS_ON", "RESPONSIBLE_FOR")
DEPTH = 3
OWN_FILE = re.compile(r"[\w./-]+\.(md|ya?ml|json|csv)$")
NOT_A_CAUSE = "A link shows that two things are related in our records. It does not show that one caused the other."
COLUMNS = {"Claim": "reports", "Indicator": "reports", "Topic": "reports", "Place": "place"}
# Shown first, and left out last.
RANK = {"Claim": 0, "Place": 1, "Topic": 1, "Indicator": 2, "Source": 3, "Institution": 4}

# What each link says, why we joined the two, and what a reader could wrongly take from it.
# {a} is the start and {b} the end.
WORDS = {
    ("LOCATED_IN", "Place"): (
        "{a} is in {b}, or partly in it.", "Their areas overlap on the official map.",
        "That every part of {a} gets the same service."),
    ("MEASURES", "Indicator"): (
        "“{a}” measures something about {b}.", "The definition of the measure names this topic.",
        "Everything about {b}."),
    ("DERIVED_FROM", "Claim"): (
        "This finding comes from {b}.", "The finding keeps a list of the sources it was worked out from.",
        "Anything that {b} does not record."),
    ("DERIVED_FROM", "Indicator"): (
        "“{a}” is worked out from {b}.", "The definition of the measure names this source.",
        "Anything that {b} does not record."),
    ("REPORTS_ON", "Claim"): (
        "This finding is about {b}.", "The figures were added up for this place.", "What happens outside {b}."),
    ("REPORTS_ON", "Source"): (
        "{a} holds records about {b}.", "A person noted what the source covers.",
        "That every problem was recorded."),
    ("PUBLISHED_BY", "Source"): (
        "{b} publishes {a}.", "Our list of sources names the publisher.", "That {b} checked every record."),
    ("RESPONSIBLE_FOR", "Institution"): (
        "{a} has a duty for {b}.", "The law gives this duty.", "That {a} caused a problem, or solved one."),
    ("CONTRADICTS", "Claim"): (
        "This finding does not agree with another one.", "Their figures differ for the same thing.",
        "Which of the two is right."),
}


class NotReady(RuntimeError):
    """The graph has not been built on this warehouse."""


@lru_cache(maxsize=1)
def _taxonomy():
    return load_taxonomy(taxonomy_path())


def _place(store: Store, place_id: str) -> PlaceOption:
    row = store.place(place_id)
    return PlaceOption(place_id=place_id, place_type=row[0], name=row[1])


def _keep(walk: WalkResult, claims: set[str], place: str | None, topic: str | None, indicators: set[str]) -> set[str]:
    """The nodes that say something about these claims, this place and this topic."""
    links = [(e["src_id"], e["edge_type"], e["dst_id"]) for e in walk.edges]
    keep = claims | {x for x in (place, topic) if x}
    keep |= {b for a, kind, b in links if a in claims and kind == "REPORTS_ON"}
    keep |= {b for a, kind, b in links if a in claims and kind == "DERIVED_FROM" and b.startswith("Source:")}
    keep |= {b for a, kind, b in links if a in claims and kind == "DERIVED_FROM" and b in indicators}
    if topic:
        keep |= {a for a, kind, b in links if kind == "MEASURES" and b == topic and a in indicators}
        keep |= {a for a, kind, b in links if kind in ("REPORTS_ON", "RESPONSIBLE_FOR") and b == topic}
    else:
        keep |= {b for a, kind, b in links if kind == "MEASURES" and a in keep}
        topics = {x for x in keep if x.startswith("Topic:")}
        keep |= {a for a, kind, b in links if kind == "RESPONSIBLE_FOR" and b in topics}
    while up := {b for a, kind, b in links if kind == "LOCATED_IN" and a in keep} - keep:
        keep |= up
    keep |= {b for a, kind, b in links if kind == "PUBLISHED_BY" and a in keep}
    return keep


def _note(node: dict[str, Any]) -> str | None:
    kind, props = node["node_type"], node["props"]
    if kind == "Place":
        return str(props["place_type"]).capitalize()
    if kind == "Source":
        return "Public dataset"
    if kind == "Indicator":
        return "Measure"
    return {"Claim": "Finding", "Topic": "Topic", "Institution": "Institution"}.get(kind)


def _link(
    store: Store, edge: dict[str, Any], nodes: dict[str, dict[str, Any]], fetched: dict[str, datetime],
) -> s.ConnectionLink | None:
    a, b, proof = nodes[edge["src_id"]], nodes[edge["dst_id"]], edge["evidence"]
    words = WORDS.get((edge["edge_type"], a["node_type"]))
    if words is None:
        return None  # a kind of link that nobody has put in plain words yet
    names = {"a": a["label"], "b": b["label"]}
    reference = str(proof.get("reference") or "")
    # A link to or from a source is about that source. Any other link rests on all the sources behind it.
    ends = {n["node_id"].removeprefix("Source:") for n in (a, b) if n["node_type"] == "Source"}
    sources = store.sources(ends or set(proof.get("source_ids") or []))
    dates = [fetched[x.source_id] for x in sources if x.source_id in fetched]
    return s.ConnectionLink(
        link_id=f"{edge['src_id']}|{edge['edge_type']}|{edge['dst_id']}",
        src_id=edge["src_id"], dst_id=edge["dst_id"], link_type=edge["edge_type"],
        in_words=words[0].format(**names),
        # A reference to one of our own files means nothing to a reader. It stays in the evidence.
        why=words[1] if not reference or OWN_FILE.match(reference) else f"{words[1]} {reference}",
        evidence=proof, sources=sources, fetched=max(dates) if dates else None,
        does_not_show=words[2].format(**names), origin=edge["origin"],
    )


def connections(
    store: Store, coverage: list[CoverageResult], *, claim_id: int | None = None, place_id: str | None = None,
    topic_id: str | None = None, limit: int = 40,
) -> s.ConnectionsResponse:
    """Give a claim, or a place and a topic."""
    if not has_table(store.con, "graph", "graph_node"):
        raise NotReady("the graph is not built")
    missing: list[str] = []
    if claim_id is not None:
        claim = store.claim(claim_id)
        shown, title = [claim], "What connects to this finding"
        place_id = claim.coverage.place_id
        candidates: list[dict[str, Any]] = []
    else:
        place = _place(store, place_id)
        labels = {t.topic_id: t.label for t in _taxonomy().topics}
        if topic_id not in labels:
            raise NotFound(f"unknown topic_id '{topic_id}'")
        found = assemble(store.con, QueryResult(
            query="", status="resolved", intent="overview", topics=(topic_id,),
            places=(ResolvedPlace(typed=place.name, options=(place,)),),
        ), preview=store.preview, coverage=coverage)
        ids = [c["claim_id"] for c in found.claims]
        shown = store.claims(claim_ids=ids, limit=len(ids)).claims if ids else []
        title = f"What connects to {labels[topic_id].lower()} in {place.name}"
        candidates = open_candidates(store.con, [topic_id], [place_id])
        missing = list(dict.fromkeys(x for r in found.coverage for x in r.missing))

    claims = {f"Claim:{c.claim_id}" for c in shown}
    asked_place, asked_topic = f"Place:{place_id}" if place_id else None, f"Topic:{topic_id}" if topic_id else None
    start = claims | {x for x in (asked_place, asked_topic) if x}
    known = {r[0] for r in store.con.execute(
        "select node_id from graph.graph_node where list_contains(?::varchar[], node_id)", [sorted(start)]).fetchall()}
    walk = walk_graph(store.con, known, EDGES, DEPTH)
    # The graph may be older than the contracts, so a measure that is a draft now is checked here again.
    indicators = {f"Indicator:{pack}/{key}" for key, (pack, _) in store.contracts.items()}
    keep = _keep(walk, claims & known, asked_place, asked_topic, indicators)

    kept = sorted((n for n in walk.nodes if n["node_id"] in keep),
                  key=lambda n: (RANK.get(n["node_type"], 9), n["depth"], n["node_id"]))
    room = max(limit - len(missing), 1)
    nodes = {n["node_id"]: n for n in kept[:room]}
    fetched = store.fetched_by_source()
    links = [link for e in walk.edges if e["src_id"] in nodes and e["dst_id"] in nodes
             and (link := _link(store, e, nodes, fetched)) is not None]
    return s.ConnectionsResponse(
        title=title,
        nodes=[s.ConnectionNode(node_id=n["node_id"], node_type=n["node_type"], label=n["label"], note=_note(n),
                                column=COLUMNS.get(n["node_type"], "records"), state="checked")
               for n in nodes.values()]
        + [s.ConnectionNode(node_id=f"Missing:{i}", node_type="Record", label=text[:1].upper() + text[1:],
                            note="Still needed", column="records", state="missing")
           for i, text in enumerate(missing, 1)],
        links=links, left_out=len(kept) - len(nodes),
        limitations=list(dict.fromkeys([NOT_A_CAUSE, *(x for c in shown for x in c.limitations)])),
        candidates=[m.Candidate(candidate_id=c["candidate_id"], url=c["url"], title=c["title"],
                                publisher=c["publisher"],
                                found_at=c["first_found_at"], status=c["status"]) for c in candidates],
    )
