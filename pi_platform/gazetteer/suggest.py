"""Places and topics that match what someone has typed so far (PLT-30). No AI, no guessing.

Text matches when a name, or a word in a name, starts with it. The index is built once and kept in
memory, so a suggestion never touches the warehouse. The typed text is not kept anywhere.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

import duckdb

from pi_platform.gazetteer.store import ALIAS_TABLE, PLACE_TABLE, GazetteerError, normalise
from pi_platform.taxonomy.schema import Topic

TYPE_ORDER = {"municipality": 0, "ward": 1, "suburb": 2}


@dataclass(frozen=True)
class SuggestedPlace:
    place_id: str
    place_type: str
    name: str
    wards: tuple[str, ...]  # names of the wards it lies in, largest share first; empty for a ward


@dataclass(frozen=True)
class SuggestIndex:
    places: dict[str, SuggestedPlace]
    place_terms: tuple[tuple[str, str], ...]  # (normalised name or alias, place_id)
    topic_terms: tuple[tuple[str, str], ...]  # (normalised label or synonym, topic_id)

    def find_places(self, text: str, limit: int) -> list[SuggestedPlace]:
        def tie(place_id: str, term: str) -> tuple:
            p = self.places[place_id]
            # 'ward 6' lists Ward 6, 60, 61 before 600: shorter first, then by name.
            return (TYPE_ORDER.get(p.place_type, 9), len(term), p.name, place_id)

        return [self.places[i] for i in _ranked(self.place_terms, text, tie)[:limit]]

    def find_topics(self, text: str, limit: int) -> list[str]:
        return _ranked(self.topic_terms, text, lambda topic_id, term: (len(term), topic_id))[:limit]


def _ranked(terms: Iterable[tuple[str, str]], text: str, tie) -> list[str]:
    """Ids by best match: the whole term, then its start, then the start of a later word."""
    typed = normalise(text)
    if not typed:
        return []
    best: dict[str, tuple] = {}
    for term, item in terms:
        if term == typed:
            rank = 0
        elif term.startswith(typed):
            rank = 1
        elif f" {typed}" in term:
            rank = 2
        else:
            continue
        key = (rank, *tie(item, term))
        if item not in best or key < best[item]:
            best[item] = key
    return sorted(best, key=best.__getitem__)


def build_index(con: duckdb.DuckDBPyConnection, topics: Iterable[Topic]) -> SuggestIndex:
    try:
        rows = con.execute(f"select place_id, place_type, canonical_name, parent_ids from {PLACE_TABLE}").fetchall()
        aliases = con.execute(f"select alias_norm, place_id from {ALIAS_TABLE}").fetchall()
    except duckdb.CatalogException as exc:
        raise GazetteerError("place or alias table missing; run `pi gazetteer build` first") from exc
    names = {place_id: (kind, name) for place_id, kind, name, _ in rows}
    places = {
        place_id: SuggestedPlace(place_id, kind, name, tuple(
            names[p][1] for p in parents or [] if names.get(p, ("",))[0] == "ward"))
        for place_id, kind, name, parents in rows
    }
    place_terms = {(normalise(p.name), p.place_id) for p in places.values()}
    place_terms |= {(alias, place_id) for alias, place_id in aliases if place_id in places}
    topic_terms = {(normalise(term), t.topic_id) for t in topics for term in [t.label, *t.synonyms]}
    return SuggestIndex(places, tuple(sorted(place_terms)), tuple(sorted(topic_terms)))
