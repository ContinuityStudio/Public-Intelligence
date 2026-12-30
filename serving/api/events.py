"""What was announced near a place (PLT-32). Kept apart from claims: an event is not evidence."""

from __future__ import annotations

from datetime import date

from pi_platform.config import taxonomy_path
from pi_platform.events.store import Event, load_events
from pi_platform.gazetteer.store import PLACE_TABLE
from pi_platform.taxonomy.schema import load_taxonomy
from serving.api import models as m
from serving.api import screens as s
from serving.api.store import Store

NOTE = "Close in time does not mean related. We do not know if any of these changed the number of reports."
LIMITATIONS = [
    "This list is collected by hand. It is not a full record, so no event here does not mean that nothing happened.",
    "A notice says what was planned. We do not know if the work took place on that day.",
    "An event in a suburb is shown for every ward that the suburb touches.",
]


def events(store: Store, place_id: str, topic_id: str | None, start: date | None, end: date | None) -> s.EventsResponse:
    kind, name = store.place(place_id)
    places = {pid: (pt, n, set(parents)) for pid, pt, n, parents in store.con.execute(
        f"select place_id, place_type, canonical_name, parent_ids from {PLACE_TABLE}").fetchall()}
    labels = {t.topic_id: t.label for t in load_taxonomy(taxonomy_path()).topics}

    def near(e: Event) -> bool:
        # An event whose key is unknown here is left out: its wards cannot be known.
        return e.place_id in places and (
            e.place_id == place_id or place_id in places[e.place_id][2] or e.place_id in places[place_id][2])

    found = [e for e in load_events() if near(e) and topic_id in (None, e.topic_id)
             and (start is None or (e.end or e.start) >= start) and (end is None or e.start <= end)]

    def base(e: Event) -> dict:
        return {
            "event_id": e.id, "start": e.start, "end": e.end, "kind": e.kind, "headline": e.headline,
            "publisher": e.publisher, "url": e.url,
            "place": m.PlaceRef(place_id=e.place_id, place_type=places[e.place_id][0], name=places[e.place_id][1]),
            "topic": m.TopicRef(topic_id=e.topic_id, label=labels[e.topic_id]),
        }

    return s.EventsResponse(
        place=m.PlaceRef(place_id=place_id, place_type=kind, name=name),
        events=[s.EventOut(**base(e), epistemic="reported", checked_on=e.checked_on)
                for e in found if e.status == "verified"],
        candidates=[s.EventCandidate(**base(e), label="found, not yet verified")
                    for e in found if e.status == "candidate"],
        note=NOTE, limitations=LIMITATIONS,
    )
