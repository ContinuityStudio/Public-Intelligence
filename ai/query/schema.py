"""What the model may propose for a query, and what code makes of it (02 §3 G)."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

Intent = Literal["overview", "trend", "comparison", "money", "sources"]
Status = Literal["resolved", "needs_place", "not_covered"]


class ProposedTerm(BaseModel):
    model_config = ConfigDict(extra="forbid")

    typed: str = Field(description="The words exactly as they appear in the query")
    proposed: str | None = Field(description="The matching entry from the list you were given, or null")


class ProposedPeriod(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start: str = Field(description="First day, YYYY-MM-DD")
    end: str = Field(description="Last day, YYYY-MM-DD")


class Proposal(BaseModel):
    """The structured output. Nothing here is trusted until `resolve` has checked it."""

    model_config = ConfigDict(extra="forbid")

    places: list[ProposedTerm]
    topics: list[ProposedTerm]
    period: ProposedPeriod | None = Field(description="null when the query names no year, month or quarter")
    intent: Intent


def output_format() -> dict[str, Any]:
    return {"type": "json_schema", "schema": Proposal.model_json_schema()}


@dataclass(frozen=True)
class PlaceOption:
    place_id: str
    place_type: str
    name: str


@dataclass(frozen=True)
class ResolvedPlace:
    typed: str
    options: tuple[PlaceOption, ...]
    corrected_to: str | None = None  # set when the typed words did not match but the proposed spelling did


@dataclass(frozen=True)
class Ambiguity:
    kind: Literal["spans_multiple_wards", "broad_place", "several_places", "ward_outside_place", "period_unclear"]
    message: str


@dataclass(frozen=True)
class QueryResult:
    query: str
    status: Status
    intent: Intent
    places: tuple[ResolvedPlace, ...] = ()
    topics: tuple[str, ...] = ()
    period: tuple[str, str] | None = None  # None means latest
    ambiguities: tuple[Ambiguity, ...] = ()
    unresolved_places: tuple[str, ...] = ()
    unresolved_topics: tuple[str, ...] = ()
    message: str | None = None
    interpreted_by: Literal["model", "rules"] = "model"
    notes: tuple[str, ...] = field(default=())

    @property
    def place_ids(self) -> list[str]:
        return list(dict.fromkeys(o.place_id for p in self.places for o in p.options))

    def as_dict(self) -> dict[str, Any]:
        out = asdict(self)
        out["period"] = {"start": self.period[0], "end": self.period[1]} if self.period else "latest"
        return out
