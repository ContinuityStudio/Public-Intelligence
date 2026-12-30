"""Turn a proposal into a resolved query. Code decides here, not the model.

Places go through the gazetteer and topics through the taxonomy. The typed words are tried first,
then the proposed spelling. A string that matches nothing is reported as unresolved, never guessed.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import date

import duckdb

from ai.query.schema import Ambiguity, PlaceOption, Proposal, ProposedPeriod, QueryResult, ResolvedPlace
from pi_platform.config import taxonomy_path
from pi_platform.gazetteer.store import PLACE_TABLE, Match, lookup, normalise
from pi_platform.taxonomy.schema import Taxonomy, load_taxonomy, normalise_term

NUMBERED_WARD = re.compile(r"^(?P<place>.*?)\s*\b(?:ward|wyk) (?P<number>\d+)$")
WARD_WORD = re.compile(r"\b(?:wards?|wyke?)\b")
MULTIPLE_WARDS = "spans_multiple_wards"


def topic_terms(taxonomy: Taxonomy) -> dict[str, str]:
    """Every term a topic answers to, normalised, with its topic_id."""
    return {
        normalise_term(term): t.topic_id for t in taxonomy.topics for term in (t.topic_id, t.label, *t.synonyms)
    }


def _ward_parents(con: duckdb.DuckDBPyConnection, place_id: str) -> list[str]:
    row = con.execute(f"select parent_ids from {PLACE_TABLE} where place_id = ?", [place_id]).fetchone()
    return [p for p in (row[0] or ()) if ":ward:" in p] if row else []


def match_place(con: duckdb.DuckDBPyConnection, text: str) -> tuple[list[Match], list[Ambiguity]]:
    """Gazetteer matches for one place string, including 'Khayelitsha Ward 95'.

    A ward number only counts when the words before it are a place we know, so
    'Polokwane Ward 12' is not Cape Town's ward 12.
    """
    if hits := lookup(con, text):
        return hits, []
    m = NUMBERED_WARD.match(normalise(text))
    if not m or not m["place"]:
        return [], []
    around, wards = lookup(con, m["place"]), lookup(con, f"ward {m['number']}")
    if not around or not wards:
        return [], []
    inside = {w for a in around for w in (_ward_parents(con, a.place_id) if a.place_type == "suburb" else [])}
    if inside and wards[0].place_id not in inside:
        name = wards[0].canonical_name
        return wards, [Ambiguity("ward_outside_place", f"{name} is not one of the wards {around[0].canonical_name} "
                                 f"falls in. Showing {name}.")]
    return wards, []


def _places(con, proposal: Proposal) -> tuple[list[ResolvedPlace], list[str], list[Ambiguity]]:
    resolved: list[ResolvedPlace] = []
    unresolved: list[str] = []
    ambiguities: list[Ambiguity] = []
    for term in proposal.places:
        hits, notes = match_place(con, term.typed)
        corrected = None
        if not hits and term.proposed:
            hits, notes = match_place(con, term.proposed)
            corrected = term.proposed if hits else None
        if not hits:
            unresolved.append(term.typed)
            continue
        ambiguities += notes
        options = tuple(PlaceOption(h.place_id, h.place_type, h.canonical_name) for h in hits)
        resolved.append(ResolvedPlace(term.typed, options, corrected))
        if len(options) > 1:
            names = ", ".join(o.name for o in options)
            ambiguities.append(Ambiguity("several_places", f"'{term.typed}' matches more than one place: {names}."))
        elif options[0].place_type == "municipality":
            ambiguities.append(
                Ambiguity("broad_place", f"{options[0].name} is the whole municipality. Add a ward or suburb.")
            )
    return resolved, unresolved, ambiguities


def _asks_by_ward(con, query: str, places: Iterable[ResolvedPlace]) -> list[Ambiguity]:
    text = normalise(query)
    if not WARD_WORD.search(text) or re.search(r"\b(?:ward|wyk) \d", text):
        return []
    suburbs = [o for p in places for o in p.options if o.place_type == "suburb"]
    # Flagged even when the official suburb lies in one ward: people use names such as Khayelitsha
    # for an area much larger than the City's official suburb.
    return [
        Ambiguity(MULTIPLE_WARDS, f"People use the name {s.name} for an area that can span several wards. "
                  "Pick a ward to narrow the result.")
        for s in suburbs
    ]


def _topics(proposal: Proposal, terms: dict[str, str]) -> tuple[list[str], list[str]]:
    found: list[str] = []
    unresolved: list[str] = []
    for term in proposal.topics:
        topic = terms.get(normalise_term(term.proposed or "")) or terms.get(normalise_term(term.typed))
        if topic is None:
            unresolved.append(term.typed)
        elif topic not in found:
            found.append(topic)
    return found, unresolved


def check_period(period: ProposedPeriod | None, query: str) -> tuple[tuple[str, str] | None, list[Ambiguity]]:
    """The period only if its dates are real, in order, and every end year is written in the query."""
    if period is None:
        return None, []
    unclear = [Ambiguity("period_unclear", "The period in this query is not clear. Showing the latest figures.")]
    try:
        start, end = date.fromisoformat(period.start), date.fromisoformat(period.end)
    except ValueError:
        return None, unclear
    numbers = {int(n) % 100 for n in re.findall(r"\d+", query) if len(n) in (2, 4)}
    if start > end or not {start.year % 100, end.year % 100} <= numbers:
        return None, unclear
    return (start.isoformat(), end.isoformat()), []


def resolve(
    con: duckdb.DuckDBPyConnection, query: str, proposal: Proposal, taxonomy: Taxonomy | None = None
) -> QueryResult:
    taxonomy = taxonomy or load_taxonomy(taxonomy_path())
    places, unresolved, ambiguities = _places(con, proposal)
    topics, unknown_topics = _topics(proposal, topic_terms(taxonomy))
    period, period_notes = check_period(proposal.period, query)
    ambiguities += _asks_by_ward(con, query, places) + period_notes

    status, message = "resolved", None
    if not places and unresolved:
        status = "not_covered"
        message = (
            f"Not covered yet: we could not match {', '.join(repr(u) for u in unresolved)} to a Cape Town ward "
            "or suburb. We cover the City of Cape Town only."
        )
    elif not places:
        status, message = "needs_place", "Add a Cape Town ward or suburb to this search."
    return QueryResult(
        query=query,
        status=status,
        intent=proposal.intent,
        places=tuple(places),
        topics=tuple(topics),
        period=period,
        ambiguities=tuple(ambiguities),
        unresolved_places=tuple(unresolved),
        unresolved_topics=tuple(unknown_topics),
        message=message,
    )
