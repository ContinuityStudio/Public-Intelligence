"""Build the alias table and look up typed place names.

Places come from the dbt model harm.harm_gazetteer_place. Aliases come from the
reviewed file gazetteer/aliases.yaml plus aliases generated for every ward. Both are
written to gazetteer.gazetteer_alias by `build`.

Lookup is exact after normalisation (case, accents, punctuation, spacing). It never
guesses: text that matches nothing returns no match, and text that matches several
places returns all of them so the caller can show the ambiguity.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import duckdb
import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

from pi_platform.config import REPO_ROOT

PLACE_TABLE = "harm.harm_gazetteer_place"
ALIAS_TABLE = "gazetteer.gazetteer_alias"
ROOT_TYPE = "municipality"

AliasKind = Literal["official", "short_name", "abbreviation", "spelling", "language", "historic", "colloquial"]


def aliases_path() -> Path:
    return REPO_ROOT / "gazetteer" / "aliases.yaml"


def normalise(text: str) -> str:
    """Case folded, accents removed, punctuation as spaces, 'ward10' -> 'ward 10', single spaces."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c)).casefold()
    text = re.sub(r"[^\w\s]", " ", text).replace("_", " ")
    text = re.sub(r"(?<=[a-z])(?=\d)|(?<=\d)(?=[a-z])", " ", text)
    return " ".join(text.split())


class Alias(BaseModel):
    model_config = ConfigDict(extra="forbid")

    place_id: str
    alias: str = Field(min_length=1)
    alias_kind: AliasKind
    source: str = Field(min_length=1)


class AliasFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(ge=1)
    aliases: list[Alias] = Field(default_factory=list)

    @field_validator("aliases", mode="before")
    @classmethod
    def _none_is_empty(cls, v: object) -> object:
        return [] if v is None else v


def load_aliases(path: Path | None = None) -> list[Alias]:
    path = path or aliases_path()
    return AliasFile.model_validate(yaml.safe_load(path.read_text(encoding="utf-8"))).aliases


def ward_aliases(place_id: str, unit_id: str) -> list[Alias]:
    """'010' -> 'ward 10', 'ward 010', 'wyk 10' (Afrikaans)."""
    number = str(int(unit_id))
    forms = [("ward " + number, "short_name"), ("ward " + unit_id, "spelling"), ("wyk " + number, "language")]
    return [
        Alias(place_id=place_id, alias=a, alias_kind=k, source="generated from ward number")
        for a, k in dict(forms).items()
    ]


@dataclass(frozen=True)
class Place:
    place_id: str
    place_type: str
    canonical_name: str
    parent_ids: tuple[str, ...]
    unit_id: str | None = None


def _places(con: duckdb.DuckDBPyConnection) -> dict[str, Place]:
    rows = con.execute(
        f"select place_id, place_type, canonical_name, parent_ids, unit_id from {PLACE_TABLE}"
    ).fetchall()
    return {r[0]: Place(r[0], r[1], r[2], tuple(r[3] or ()), r[4]) for r in rows}


def check_places(places: dict[str, Place]) -> list[str]:
    """Every parent exists, and every place reaches a municipality without a cycle."""
    errors: list[str] = []
    for place in places.values():
        missing = [p for p in place.parent_ids if p not in places]
        for parent in missing:
            errors.append(f"{place.place_id}: unknown parent '{parent}'")
        if missing:
            continue
        frontier, seen = [place.place_id], set()
        reached_root = False
        while frontier:
            pid = frontier.pop()
            if pid in seen:
                continue
            seen.add(pid)
            p = places[pid]
            if p.place_type == ROOT_TYPE and not p.parent_ids:
                reached_root = True
            frontier.extend(x for x in p.parent_ids if x in places)
        if not reached_root:
            errors.append(f"{place.place_id}: parent chain does not reach a municipality")
    return errors


class GazetteerError(RuntimeError):
    pass


def build(con: duckdb.DuckDBPyConnection, path: Path | None = None) -> int:
    """Validates places and aliases, then rewrites gazetteer.gazetteer_alias. Returns the alias count."""
    places = _places(con)
    errors = check_places(places)
    aliases: list[Alias] = []
    seen: set[tuple[str, str]] = set()
    for a in load_aliases(path):
        if a.place_id not in places:
            errors.append(f"alias '{a.alias}': unknown place_id '{a.place_id}'")
        key = (a.place_id, normalise(a.alias))
        if key in seen:
            errors.append(f"alias '{a.alias}' is listed twice for {a.place_id}")
        seen.add(key)
        aliases.append(a)
    if errors:
        raise GazetteerError("; ".join(errors))
    for place in places.values():
        if place.place_type == "ward" and place.unit_id:
            for a in ward_aliases(place.place_id, place.unit_id):
                if (a.place_id, normalise(a.alias)) not in seen:
                    seen.add((a.place_id, normalise(a.alias)))
                    aliases.append(a)

    con.execute("create schema if not exists gazetteer")
    con.execute(
        f"""create or replace table {ALIAS_TABLE} (
            place_id varchar not null, alias varchar not null, alias_norm varchar not null,
            alias_kind varchar, source varchar)"""
    )
    con.executemany(
        f"insert into {ALIAS_TABLE} values (?, ?, ?, ?, ?)",
        [(a.place_id, a.alias, normalise(a.alias), a.alias_kind, a.source) for a in aliases],
    )
    return len(aliases)


@dataclass(frozen=True)
class Match:
    place_id: str
    place_type: str
    canonical_name: str
    matched: str  # 'canonical_name' or the alias kind


def lookup(con: duckdb.DuckDBPyConnection, text: str) -> list[Match]:
    """All places whose canonical name or alias equals the text after normalisation. No fuzzy matching."""
    norm = normalise(text)
    if not norm:
        return []
    try:
        con.execute(f"select 1 from {ALIAS_TABLE} limit 0")
    except duckdb.CatalogException as exc:
        raise GazetteerError("alias table missing; run `pi gazetteer build` first") from exc
    places = _places(con)
    hits: dict[str, str] = {}
    for p in places.values():
        if normalise(p.canonical_name) == norm:
            hits[p.place_id] = "canonical_name"
    for place_id, kind in con.execute(
        f"select place_id, alias_kind from {ALIAS_TABLE} where alias_norm = ? order by place_id", [norm]
    ).fetchall():
        hits.setdefault(place_id, kind)
    return [
        Match(pid, places[pid].place_type, places[pid].canonical_name, how)
        for pid, how in sorted(hits.items())
        if pid in places
    ]
