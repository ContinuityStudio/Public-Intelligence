"""Response shapes. Every finding must say where it comes from and what it cannot tell you, so those
fields are required here: a response without them fails instead of being served."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class _Out(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SourceRef(_Out):
    source_id: str
    title: str
    publisher: str
    url: str
    licence: str
    evidence_kind: Literal["verified", "reported", "estimate", "inference"]


class Dates(_Out):
    start: date
    end: date
    fetched: datetime | None = Field(description="When the newest source file behind this was fetched.")


class Coverage(_Out):
    place_id: str | None = Field(description="Null when the finding covers every ward.")
    boundary_vintage: str
    note: str


class Finding(_Out):
    """Fields that every finding carries."""

    sources: list[SourceRef] = Field(min_length=1)
    dates: Dates
    coverage: Coverage
    definitions: list[str] = Field(min_length=1)
    limitations: list[str] = Field(min_length=1)
    confidence: Literal["high", "medium", "low"] = Field(description="The lowest confidence of any part.")


class IndicatorSummary(_Out):
    contract: str
    status: str
    nature: Literal["measure", "proxy", "experimental"] = Field(
        description="Show this next to the value. A proxy stands in for something we cannot measure."
    )
    definition: str


class IndicatorResponse(Finding):
    contract: str
    status: str
    nature: Literal["measure", "proxy", "experimental"] = Field(
        description="Show this next to the value. A proxy stands in for something we cannot measure."
    )
    licence: str
    columns: dict[str, str] = Field(description="What each field of a row means.")
    total: int = Field(description="Rows that match, before `limit` and `offset`.")
    rows: list[dict[str, Any]]


class EvidenceRef(_Out):
    evidence_kind: str
    table: str | None
    row_keys: dict[str, Any] | None
    source_ids: list[str]
    transform_run_id: str | None


class ClaimOut(Finding):
    claim_id: int
    level: Literal["observation", "association", "explanation"]
    epistemic: Literal["known", "estimated", "reported"]
    text: str
    values: dict[str, Any]
    author_type: str
    release: str
    supersedes: int | None
    evidence: list[EvidenceRef] = Field(min_length=1)


class ClaimsResponse(_Out):
    total: int
    claims: list[ClaimOut]


class CorrectionIn(BaseModel):
    """A report that something is wrong. It asks for no name or contact details."""

    model_config = ConfigDict(extra="forbid")

    about: Literal["claim", "indicator", "link", "other"]
    ref: str | None = Field(None, max_length=300, description="claim_id, contract or link_id the report is about")
    message: str = Field(min_length=10, max_length=2000, description="What is wrong. Leave out personal details.")


class CorrectionOut(_Out):
    correction_id: str
    status: Literal["queued"] = "queued"
    note: str


# --- search (PLT-23) ----------------------------------------------------------------------------------

Lens = Literal["citizen", "journalist", "councillor", "researcher"]
Section = Literal["summary", "claims", "limitations", "conflicts", "sources", "path", "candidates"]


class PlaceRef(_Out):
    place_id: str
    place_type: str
    name: str


class PlaceMatch(_Out):
    typed: str
    corrected_to: str | None = Field(description="Set when the typed words did not match and this spelling did.")
    options: list[PlaceRef] = Field(min_length=1, description="More than one when the name is ambiguous.")


class TopicRef(_Out):
    topic_id: str
    label: str


class Period(_Out):
    start: date
    end: date


class AmbiguityOut(_Out):
    kind: str
    message: str


class ResolvedQuery(_Out):
    text: str = Field(description="The query without e-mail addresses, long numbers and street addresses.")
    intent: Literal["overview", "trend", "comparison", "money", "sources"]
    places: list[PlaceMatch]
    topics: list[TopicRef]
    period: Period | None = Field(description="Null means the latest figures.")
    ambiguities: list[AmbiguityOut]
    unresolved_places: list[str]
    unresolved_topics: list[str]
    interpreted_by: Literal["model", "rules"]


class CoverageRow(_Out):
    topic_id: str
    topic: str
    place_id: str
    place: str
    covered: bool
    missing: list[str] = Field(description="What is still needed. Empty when covered.")


class Candidate(_Out):
    """A source that an earlier search found. Nobody has verified it, and no claim rests on it."""

    candidate_id: int
    url: str
    title: str | None
    publisher: str | None
    found_at: datetime
    status: Literal["candidate", "in_review"]
    label: Literal["found, not yet verified"] = "found, not yet verified"


class Conflict(_Out):
    conflict_id: str
    between: list[str]
    evidence: dict[str, Any]


class PathNode(_Out):
    node_id: str
    node_type: str
    label: str


class PathEdge(_Out):
    src_id: str
    edge_type: str
    dst_id: str
    evidence: dict[str, Any]


class GraphPath(_Out):
    nodes: list[PathNode]
    edges: list[PathEdge]


class StepOut(_Out):
    tool: str
    arguments: dict[str, Any]
    returned: int


class SummaryOut(_Out):
    text: str = Field(description="Each sentence ends with the claim it comes from, as [[c:12]].")
    claim_ids: list[int]
    label: str


class NotCoveredYet(_Out):
    reason: str
    nearest: list[CoverageRow] = Field(description="The closest things we do cover.")
    requests: int = Field(description="How many people asked for this before.")


class Presentation(_Out):
    """The only part of a result that depends on the lens. Every section is always listed."""

    lens: Lens
    label: str
    wording: Literal["plain", "technical"]
    section_order: list[Section] = Field(min_length=7, max_length=7)
    open_sections: list[Section] = Field(description="Shown open at first. The others are closed, never hidden.")
    always_open: list[Section] = ["limitations"]


class SearchResponse(_Out):
    query: ResolvedQuery
    state: Literal["covered", "partly_covered", "preview", "not_covered", "needs_place"]
    coverage: list[CoverageRow]
    claims: list[ClaimOut] = Field(description="Verified findings.")
    limitations: list[str] = Field(description="Every limitation of the claims shown.")
    conflicts: list[Conflict]
    candidates: list[Candidate] = Field(description="Unverified sources. Never mix them with claims.")
    path: GraphPath
    steps: list[StepOut]
    summary: SummaryOut | None
    not_covered_yet: NotCoveredYet | None
    presentation: Presentation


class CoverageRequestIn(BaseModel):
    """Someone asks us to cover something. It asks for no name or contact details."""

    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=2, max_length=300)
    place_id: str | None = Field(None, max_length=100)
    topic_id: str | None = Field(None, max_length=100)


class CoverageRequestOut(_Out):
    request_id: str
    status: Literal["queued"] = "queued"
    note: str
