"""Every place with its wards, and which page of the website answers a search (PLT-35).

The website is static, so a search without JavaScript is one request to `GET /find`. It reads the search the
same way as `GET /search` and sends the reader to a page. It never picks one of several places by itself.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from typing import Any

import duckdb

from ai.query.schema import QueryResult
from pi_platform.gazetteer.store import ALIAS_TABLE, PLACE_TABLE, normalise
from serving.api import models as m
from serving.api import screens as s

WATER = "water_and_sanitation"  # the only topic with pages of its own so far
MAP, NOT_UNDERSTOOD, OUTSIDE = "/explore/", "/not-understood/", "/outside/"


def slug(text: str) -> str:
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", plain).strip("-") or "place"


class Places:
    """Read once when the server starts. The gazetteer does not change while it runs."""

    def __init__(self, con: duckdb.DuckDBPyConnection):
        rows = con.execute(
            f"select place_id, place_type, canonical_name, unit_id, parent_ids from {PLACE_TABLE} order by 1"
        ).fetchall()
        times = Counter(slug(name) for _, kind, name, *_ in rows if kind == "suburb")
        self.refs = {i: m.PlaceRef(place_id=i, place_type=kind, name=name) for i, kind, name, *_ in rows}
        self.units = {i: unit for i, _, _, unit, _ in rows}
        self.wards = {i: sorted(p for p in parents or [] if ":ward:" in p) for i, kind, _, _, parents in rows
                      if kind == "suburb"}
        self.slugs = {i: slug(name) if times[slug(name)] == 1 else f"{slug(name)}-{unit}"
                      for i, kind, name, unit, _ in rows if kind == "suburb"}
        self.shared = {name: sorted(ids) for name, ids in con.execute(
            f"""select alias_norm, list(distinct place_id) from {ALIAS_TABLE}
                group by 1 having count(distinct place_id) > 1 order by 1""").fetchall()}

    def path(self, place_id: str) -> str:
        kind = self.refs[place_id].place_type
        if kind == "ward":
            return f"/water/ward-{int(self.units[place_id])}/"
        if kind == "suburb":
            # Also with one ward: the City's suburb can be much smaller than what people call by that name.
            return f"/suburb/{self.slugs[place_id]}/"
        return MAP

    def response(self) -> s.PlacesResponse:
        return s.PlacesResponse(
            suburbs=[s.Suburb(place=self.refs[i], slug=self.slugs[i], wards=[self.refs[w] for w in wards])
                     for i, wards in self.wards.items()],
            shared_names=[s.SharedName(name=name, slug=slug(name), places=[self.refs[i] for i in ids])
                          for name, ids in self.shared.items()])

    def answer(self, q: QueryResult) -> str:
        """The page for a search. The address never holds the words that were typed."""
        other = [t for t in q.topics if t != WATER]
        if other:
            options = q.places[0].options if len(q.places) == 1 else ()
            ward = options[0] if len(options) == 1 and options[0].place_type == "ward" else None
            return topic_path(other[0]) + (f"ward-{int(self.units[ward.place_id])}/" if ward else "")
        if q.unresolved_places:
            return OUTSIDE
        if len(q.places) > 1:
            named = [p.options[0] for p in q.places if len(p.options) == 1 and p.options[0].place_type == "ward"]
            if len(named) < len(q.places):
                return NOT_UNDERSTOOD  # a suburb can be in several wards, so the reader has to choose
            return f"/compare/?wards={','.join(str(n) for n in sorted({int(self.units[p.place_id]) for p in named}))}"
        if q.places:
            options = q.places[0].options
            if len(options) == 1:
                return self.path(options[0].place_id)
            name = normalise(q.places[0].typed)
            return f"/choose/{slug(name)}/" if name in self.shared else NOT_UNDERSTOOD
        return MAP if q.topics else NOT_UNDERSTOOD


def topic_path(topic_id: str) -> str:
    return MAP if topic_id == WATER else f"/ask/{topic_id.replace('_', '-')}/"


def request_text(form: dict[str, Any], label: str) -> str:
    """What the queue keeps from the request form: the topic, and the place if one was given."""
    place = str(form.get("place", "")).strip()[:120]
    return f"{label} in {place}" if place else label
