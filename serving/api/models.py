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
    definition: str


class IndicatorResponse(Finding):
    contract: str
    status: str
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

    about: Literal["claim", "indicator", "other"]
    ref: str | None = Field(None, max_length=200, description="claim_id or contract the report is about")
    message: str = Field(min_length=10, max_length=2000, description="What is wrong. Leave out personal details.")


class CorrectionOut(_Out):
    correction_id: str
    status: Literal["queued"] = "queued"
    note: str
