"""GET /coverage: what is covered, what is missing and what people asked for (PLT-31)."""

from __future__ import annotations

from collections import Counter

from pi_platform.coverage.store import CoverageResult, request_counts
from serving.api import models as m
from serving.api import screens as s
from serving.api.search import coverage_rows, topic_labels
from serving.api.store import NotFound, Store


def coverage(
    store: Store, results: list[CoverageResult], place_id: str | None = None, topic_id: str | None = None,
) -> s.CoverageResponse:
    """A summary per topic. Rows per place come only when a place or a topic was asked for."""
    labels = topic_labels()
    if topic_id is not None and topic_id not in labels:
        raise NotFound(f"unknown topic_id '{topic_id}'")
    if place_id is not None:
        store.place(place_id)
    asked: Counter[str] = Counter()
    for r in request_counts(store.con):  # counts only: the text that people typed never leaves the store
        if r["topic_id"] and place_id in (None, r["place_id"]):
            asked[r["topic_id"]] += r["requests"]
    topics = []
    for topic in [topic_id] if topic_id else sorted(labels, key=labels.__getitem__):
        here = [r for r in results if r.topic_id == topic and place_id in (None, r.place_id)]
        gaps = Counter(x for r in here for x in r.missing)
        topics.append(s.TopicCoverage(
            topic=m.TopicRef(topic_id=topic, label=labels[topic]),
            covered_places=sum(r.covered for r in here), places=len(here),
            missing=[text for text, _ in sorted(gaps.items(), key=lambda kv: (-kv[1], kv[0]))],
            requests=asked[topic],
        ))
    rows = [r for r in results if place_id in (None, r.place_id) and topic_id in (None, r.topic_id)]
    return s.CoverageResponse(topics=topics, rows=coverage_rows(store, rows) if place_id or topic_id else [])
