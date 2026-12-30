"""GET /search: one query in, the evidence we hold out (PLT-23).

A lens changes the `presentation` part of the payload and nothing else. It is worked out from the
lens name alone, after the facts are fixed, so it has no way to change them (03 §8).
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any, get_args

from ai.agent.assemble import Evidence, assemble
from ai.agent.summary import summarise
from ai.client import AIClient
from ai.query.interpret import interpret
from ai.query.schema import QueryResult
from pi_platform.coverage.store import CoverageResult, request_counts
from pi_platform.gazetteer.store import PLACE_TABLE
from pi_platform.taxonomy.schema import load_taxonomy
from serving.api import models as m
from serving.api.store import Store

LENSES: dict[str, m.Presentation] = {
    "citizen": m.Presentation(
        lens="citizen", label="Concerned citizen", wording="plain", open_sections=["claims"],
        section_order=["summary", "claims", "limitations", "conflicts", "sources", "path", "candidates"],
    ),
    "journalist": m.Presentation(
        lens="journalist", label="Journalist", wording="plain", open_sections=["claims", "sources", "conflicts"],
        section_order=["sources", "conflicts", "claims", "limitations", "summary", "path", "candidates"],
    ),
    "councillor": m.Presentation(
        lens="councillor", label="Ward councillor", wording="plain", open_sections=["claims"],
        section_order=["claims", "limitations", "summary", "conflicts", "sources", "path", "candidates"],
    ),
    "researcher": m.Presentation(
        lens="researcher", label="Researcher", wording="technical",
        open_sections=["claims", "sources", "path", "conflicts"],
        section_order=["claims", "limitations", "path", "sources", "conflicts", "summary", "candidates"],
    ),
}
assert set(LENSES) == set(get_args(m.Lens))


@lru_cache(maxsize=1)
def topic_labels() -> dict[str, str]:
    from pi_platform.config import taxonomy_path

    return {t.topic_id: t.label for t in load_taxonomy(taxonomy_path()).topics}


def coverage_rows(store: Store, results: list[CoverageResult]) -> list[m.CoverageRow]:
    ids = sorted({r.place_id for r in results})
    names = dict(store.con.execute(
        f"select place_id, canonical_name from {PLACE_TABLE} where list_contains(?::varchar[], place_id)", [ids]
    ).fetchall())
    labels = topic_labels()
    return [
        m.CoverageRow(topic_id=r.topic_id, topic=labels[r.topic_id], place_id=r.place_id, place=names[r.place_id],
                      covered=r.covered, missing=r.missing)
        for r in results
    ]


def _resolved(q: QueryResult) -> m.ResolvedQuery:
    labels = topic_labels()
    return m.ResolvedQuery(
        text=q.query, intent=q.intent,
        places=[m.PlaceMatch(typed=p.typed, corrected_to=p.corrected_to,
                             options=[m.PlaceRef(place_id=o.place_id, place_type=o.place_type, name=o.name)
                                      for o in p.options]) for p in q.places],
        topics=[m.TopicRef(topic_id=t, label=labels[t]) for t in q.topics],
        period=m.Period(start=q.period[0], end=q.period[1]) if q.period else None,
        ambiguities=[m.AmbiguityOut(kind=a.kind, message=a.message) for a in q.ambiguities],
        unresolved_places=list(q.unresolved_places), unresolved_topics=list(q.unresolved_topics),
        interpreted_by=q.interpreted_by,
    )


def _requests(store: Store, evidence: Evidence, q: QueryResult) -> int:
    """How many others asked for one of the pairs that are missing here."""
    missing = {(r.place_id, r.topic_id) for r in evidence.coverage if not r.covered}
    topics = set(q.topics) or {None}
    missing |= {(None, t) for t in topics} if not evidence.coverage else set()
    return sum(c["requests"] for c in request_counts(store.con) if (c["place_id"], c["topic_id"]) in missing)


def search(
    store: Store, text: str, lens: m.Lens, coverage: list[CoverageResult], ai: AIClient | None = None,
    summaries: bool = False,
) -> m.SearchResponse:
    q = interpret(store.con, text, ai)
    evidence = assemble(store.con, q, preview=store.preview, coverage=coverage)
    ids = [c["claim_id"] for c in evidence.claims]
    claims = store.claims(claim_ids=ids, limit=len(ids)).claims if ids else []

    summary = summarise(evidence.claims, ai) if summaries and ai is not None else None
    gap: dict[str, Any] | None = None
    if evidence.state in ("not_covered", "needs_place", "partly_covered"):
        gap = {
            "reason": evidence.reason or "part of this search is not covered yet",
            "nearest": coverage_rows(store, evidence.nearest),
            "requests": _requests(store, evidence, q),
        }
    return m.SearchResponse(
        query=_resolved(q),
        state=evidence.state,
        coverage=coverage_rows(store, evidence.coverage),
        claims=claims,
        limitations=list(dict.fromkeys(x for c in claims for x in c.limitations)),
        conflicts=[m.Conflict(conflict_id=f"{e['src_id']}|{e['dst_id']}", between=[e["src_id"], e["dst_id"]],
                              evidence=e["evidence"]) for e in evidence.conflicts],
        candidates=[m.Candidate(candidate_id=c["candidate_id"], url=c["url"], title=c["title"],
                                publisher=c["publisher"],
                                found_at=c["first_found_at"], status=c["status"]) for c in evidence.candidates],
        path=m.GraphPath(
            nodes=[m.PathNode(node_id=n["node_id"], node_type=n["node_type"], label=n["label"])
                   for n in evidence.nodes],
            edges=[m.PathEdge(src_id=e["src_id"], edge_type=e["edge_type"], dst_id=e["dst_id"],
                              evidence=e["evidence"]) for e in evidence.edges],
        ),
        steps=[m.StepOut(tool=s.tool, arguments=s.arguments, returned=s.returned) for s in evidence.steps],
        summary=m.SummaryOut(text=summary.text, claim_ids=list(summary.claim_ids), label=summary.label)
        if summary else None,
        not_covered_yet=m.NotCoveredYet(**gap) if gap else None,
        presentation=LENSES[lens],
    )
