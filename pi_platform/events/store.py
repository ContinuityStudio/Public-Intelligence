"""Dated events that are shown near a finding (PLT-32): City works and news.

Each topic pack may keep an `events.yaml`, reviewed by pull request. An event is a headline, a date, a
place and a link. It is never evidence for a claim, and nothing here says that it changed anything.
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path
from typing import Literal

import duckdb
import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from pi_platform.config import domains_dir, taxonomy_path
from pi_platform.gazetteer.store import PLACE_TABLE
from pi_platform.taxonomy.schema import load_taxonomy

CAUSAL = re.compile(
    r"\b(because|caus\w+|due to|led to|leads to|result\w*|therefore|thanks to|blam\w+|explain\w*|trigger\w*|"
    r"as a consequence|made (?:it )?(?:worse|better))\b",
    re.IGNORECASE,
)


class Event(BaseModel):
    # Extra fields are refused, so nobody can store text from the page.
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9-]+$")
    start: date
    end: date | None = None
    place_id: str = Field(pattern=r"^cct:(municipality:cape_town|ward:\d{4}:\d{3}|suburb:\d+)$")
    place_name: str = Field(min_length=1)
    topic_id: str
    kind: Literal["planned_work", "news"]
    headline: str = Field(min_length=10, max_length=120)
    publisher: str = Field(min_length=1)
    url: str = Field(pattern=r"^https://[^\s@]+$")
    status: Literal["verified", "candidate"]
    checked_on: date | None = None

    @field_validator("headline")
    @classmethod
    def _no_cause(cls, v: str) -> str:
        if found := CAUSAL.search(v):
            raise ValueError(f"a headline must not state a cause or an effect: '{found.group()}'")
        return v

    @model_validator(mode="after")
    def _dates(self) -> Event:
        if self.end and self.end < self.start:
            raise ValueError("end is before start")
        if (self.status == "verified") != (self.checked_on is not None):
            raise ValueError("a verified event needs checked_on, and a candidate must not have it")
        return self


def load_events(root: Path | None = None) -> list[Event]:
    """Every event of every topic pack, oldest first."""
    found = [
        Event.model_validate(e)
        for path in sorted((root or domains_dir()).glob("*/events.yaml"))
        for e in (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("events") or []
    ]
    return sorted(found, key=lambda e: (e.start, e.id))


def check_events(root: Path | None = None, warehouse: str | None = None) -> list[str]:
    """Problems in the event files. With a warehouse, also compares every place with the gazetteer."""
    try:
        events = load_events(root)
    except ValueError as exc:
        return [str(exc)]
    ids = [e.id for e in events]
    errors = [f"{i}: the id is used twice" for i in sorted({i for i in ids if ids.count(i) > 1})]
    topics = {t.topic_id for t in load_taxonomy(taxonomy_path()).topics}
    errors += [f"{e.id}: unknown topic '{e.topic_id}'" for e in events if e.topic_id not in topics]
    if warehouse:
        with duckdb.connect(warehouse, read_only=True) as con:
            names = dict(con.execute(f"select place_id, canonical_name from {PLACE_TABLE}").fetchall())
        for e in events:
            if e.place_id not in names:
                errors.append(f"{e.id}: {e.place_id} is not in the gazetteer")
            elif names[e.place_id] != e.place_name:
                errors.append(f"{e.id}: {e.place_id} is {names[e.place_id]}, not {e.place_name}")
    return errors


def run(warehouse: str | None = None) -> int:
    errors = check_events(warehouse=warehouse)
    for err in errors:
        print(f"FAIL {err}")
    if errors:
        return 2
    events = load_events()
    verified = sum(e.status == "verified" for e in events)
    print(f"ok  {len(events)} events, {verified} verified" + ("" if warehouse else " (places not compared)"))
    return 0
