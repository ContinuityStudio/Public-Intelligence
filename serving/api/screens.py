"""Response shapes for the designed screens (PLT-25). GET /search is in `models`.

A number is never sent alone. `Cell` says whether it is shown, hidden or missing, so a hidden count
or a missing record can never be read as zero.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Annotated, Any, Literal

from pydantic import Field, model_validator

from serving.api.models import (
    Candidate,
    ClaimOut,
    CoverageRow,
    Finding,
    Period,
    PlaceRef,
    SourceRef,
    TopicRef,
    _Out,
)

Nature = Literal["measure", "proxy", "experimental"]
Band = Literal["above", "within", "below"]


class Shown(_Out):
    state: Literal["shown"] = "shown"
    value: float
    provisional: bool = Field(description="True while the City is still adding records for this period.")


class Hidden(_Out):
    state: Literal["hidden"] = "hidden"
    reason: str = Field(description="For example: fewer than 5 reports.")


class Missing(_Out):
    state: Literal["missing"] = "missing"
    reason: str = Field(description="What is missing. A missing value is not zero.")


Cell = Annotated[Shown | Hidden | Missing, Field(discriminator="state")]


class Measure(_Out):
    measure_group: str
    label: str
    nature: Nature


# --- result page --------------------------------------------------------------------------------------


class ExpectedRange(_Out):
    low: float
    expected: float = Field(gt=0)
    high: float


class MonthPoint(_Out):
    month: date
    reports: Cell
    ratio: Cell = Field(description="Reports divided by the expected number.")
    range: ExpectedRange | None = Field(description="Null when there is no fair baseline; see `no_range_reason`.")
    no_range_reason: str | None
    band: Band | None = Field(description="Null for provisional or hidden months, and when there is no range.")

    @model_validator(mode="after")
    def _honest(self) -> MonthPoint:
        if (self.range is None) == (self.no_range_reason is None):
            raise ValueError("give either a range or the reason why there is none")
        if self.band and (self.range is None or not isinstance(self.reports, Shown) or self.reports.provisional):
            raise ValueError("only a shown, settled month with a range has a band")
        return self


class SeriesResponse(Finding):
    """One place, month by month, for each measure group. Months with no reports are shown as 0."""

    place: PlaceRef
    series: list[MeasureSeries] = Field(min_length=1)
    method_url: str


class MeasureSeries(_Out):
    measure: Measure
    epistemic: Literal["known", "estimated", "reported"]
    months: list[MonthPoint] = Field(min_length=1)


class WardPoint(_Out):
    place: PlaceRef
    reports: Cell
    expected: float | None = Field(description="Null when there is no fair baseline.")
    ratio: Cell = Field(description="Reports divided by the expected number.")
    low: float | None = Field(description="Low end of the 90% interval. Wide for wards with few reports.")
    high: float | None
    band: Band | None


class ComparisonResponse(Finding):
    """Every ward against its own expected level. Ordered by ward number: this is not a ranking."""

    measure: Measure
    period: Period
    wards: list[WardPoint]

    @model_validator(mode="after")
    def _by_ward_number(self) -> ComparisonResponse:
        ids = [w.place.place_id for w in self.wards]
        if ids != sorted(ids):
            raise ValueError("wards must be ordered by ward number, never by value")
        return self


Mark = Literal["above", "within", "below", "provisional", "hidden", "missing"]


class WardLine(_Out):
    """One ward over time. The three lists have one entry for each month."""

    place: PlaceRef
    marks: list[Mark] = Field(description="Hidden: a small count. Missing: no fair expected number. Provisional: "
                              "the month is not settled, so it is not judged.")
    reports: list[int | None] = Field(description="Null when hidden.")
    ratios: list[float | None] = Field(description="Reports divided by the expected number, or null.")


class WardMonthsResponse(Finding):
    """GET /ward-months: every ward in every month, small enough for a map that moves through time."""

    measure: Measure
    months: list[date] = Field(min_length=1)
    provisional: list[bool]
    wards: list[WardLine]

    @model_validator(mode="after")
    def _lists_fit(self) -> WardMonthsResponse:
        ids = [w.place.place_id for w in self.wards]
        if ids != sorted(ids):
            raise ValueError("wards must be ordered by ward number, never by value")
        for w in self.wards:
            if {len(w.marks), len(w.reports), len(w.ratios), len(self.provisional)} != {len(self.months)}:
                raise ValueError(f"{w.place.name} does not have one entry for each month")
            if any(m == "hidden" and (n is not None or r is not None)
                   for m, n, r in zip(w.marks, w.reports, w.ratios, strict=True)):
                raise ValueError(f"{w.place.name} shows a hidden count")
        return self


class WardMap(_Out):
    """GET /wards: GeoJSON, with the source of the boundaries."""

    type: Literal["FeatureCollection"]
    source: dict[str, str | None]
    note: str
    features: list[dict[str, Any]] = Field(min_length=1)


class AreaCell(_Out):
    cell: str = Field(description="H3 cell, resolution 8 (about 0.7 square kilometres).")
    outline: list[tuple[float, float]] = Field(min_length=6, description="Corners as longitude, latitude.")
    reports: Cell
    crosses_ward_boundary: bool


class AreaResponse(Finding):
    place: PlaceRef
    measure: Measure
    period: Period
    located_share: float = Field(ge=0, le=1, description="Share of reports in this period that have a location.")
    cells: list[AreaCell]


class Check(_Out):
    """One possible explanation and what the data says about it. It never states a cause."""

    check_id: str
    question: str
    verdict: Literal["supported", "not_supported", "cannot_tell", "missing"]
    verdict_label: str
    finding: str
    compared_with: str | None = Field(description="Name of the second line in the small chart.")
    line: list[Cell]
    other_line: list[Cell]
    needed: str | None = Field(description="The record that would settle it, when the verdict is `missing`.")


class RecordRequest(_Out):
    """A draft that the reader edits and sends. We never send it, and never receive what the reader writes."""

    text: str
    send_url: str = Field(description="Where the City takes such requests.")
    reviewed: bool = Field(description="False until a person who knows the law has checked the text.")


class ExplanationResponse(Finding):
    place: PlaceRef
    measure: Measure
    period: Period
    checks: list[Check] = Field(min_length=1)
    reviewed_by: str | None = Field(description="Null until a person has approved the rules and the wording.")
    record_request: RecordRequest | None = Field(description="Null when no record is missing, or in public until "
                                                 "its text has been checked.")


# --- events --------------------------------------------------------------------------------------------


class _Event(_Out):
    event_id: str
    start: date
    end: date | None = Field(description="Null when the event is on one day.")
    kind: Literal["planned_work", "news"]
    headline: str = Field(description="In our own words. It never states a cause or an effect.")
    publisher: str
    url: str
    place: PlaceRef = Field(description="Where the event is. It can be a suburb inside or across the ward.")
    topic: TopicRef


class EventOut(_Event):
    epistemic: Literal["reported"] = Field(description="The publisher announced it. That it took place is not checked.")
    checked_on: date = Field(description="When the date and the place were compared with the linked page.")


class EventCandidate(_Event):
    label: str = Field(description="Show this with the event. Nobody has checked it.")


class EventsResponse(_Out):
    place: PlaceRef
    events: list[EventOut] = Field(description="Oldest first. Events are not findings and not evidence for one.")
    candidates: list[EventCandidate] = Field(description="Unverified events. Never mix them with `events`.")
    note: str = Field(description="Show this with every list of events.")
    limitations: list[str]


# --- connections --------------------------------------------------------------------------------------


class ConnectionNode(_Out):
    node_id: str
    node_type: str
    label: str
    note: str | None
    column: Literal["reports", "place", "records"]
    state: Literal["checked", "not_verified", "missing"]


class ConnectionLink(_Out):
    link_id: str
    src_id: str
    dst_id: str
    link_type: str
    in_words: str = Field(description="For example: Ward 61 is in the City of Cape Town.")
    why: str
    evidence: dict[str, Any] = Field(min_length=1)
    sources: list[SourceRef] = Field(description="Empty when the link rests on a law or another document.")
    fetched: datetime | None = Field(description="When the newest source file behind this was fetched.")
    does_not_show: str
    origin: Literal["generated", "curated"]


class ConnectionsResponse(_Out):
    title: str
    nodes: list[ConnectionNode]
    links: list[ConnectionLink]
    left_out: int = Field(ge=0, description="Nodes not returned because of the size limit.")
    limitations: list[str]
    candidates: list[Candidate] = Field(description="Unverified sources. They have no links.")

    @model_validator(mode="after")
    def _links_have_ends(self) -> ConnectionsResponse:
        ids = {n.node_id for n in self.nodes}
        if any({x.src_id, x.dst_id} - ids for x in self.links):
            raise ValueError("a link points at a node that is not in the response")
        return self


# --- proof --------------------------------------------------------------------------------------------


class CleaningStep(_Out):
    step: str
    label: str
    records: Cell


class ProofPart(_Out):
    part: Literal["figure", "measure", "records", "missing"]
    title: str
    note: str


class ClaimVersion(_Out):
    claim_id: int
    text: str
    release: str
    created_at: datetime
    reason: str | None = Field(description="Why it replaced the version before it. Null for the first version.")


class ProofResponse(_Out):
    claim: ClaimOut
    review: Literal["not_reviewed", "reviewed"]
    steps: list[CleaningStep] = Field(description="Records left after each step, counted by the pipeline. "
                                     "City totals are rounded to the nearest 10 per month.")
    steps_period: Period | None
    parts: list[ProofPart]
    versions: list[ClaimVersion] = Field(min_length=1, description="Newest first.")
    rows: list[dict[str, Any]] = Field(description="The published rows behind the figure. Never single requests.")
    method_url: str


class FigureRow(_Out):
    """One month behind a figure. A hidden count stays hidden, and so does everything worked out from it."""

    month: date
    reports: Cell
    expected: float | None
    range_low: float | None
    range_high: float | None
    ratio: Cell


class FigureProof(Finding):
    """How to check the monthly figures of one ward and one kind of report. The same parts as a claim's proof."""

    place: PlaceRef
    measure: Measure
    epistemic: Literal["known", "estimated", "reported"]
    review: Literal["not_reviewed", "reviewed"]
    steps: list[CleaningStep]
    steps_period: Period
    parts: list[ProofPart]
    rows: list[FigureRow] = Field(min_length=1)
    method_url: str


class CorrectionEntry(_Out):
    corrected_at: datetime
    claim_id: int
    was: str
    now: str
    reason: str


class CorrectionsResponse(_Out):
    total: int
    corrections: list[CorrectionEntry]


# --- home and search field ----------------------------------------------------------------------------


class Signal(_Out):
    place: PlaceRef
    measure: Measure
    direction: Band
    since: date
    in_words: str
    epistemic: Literal["known", "estimated", "reported"]
    period: Period
    points: list[Cell]
    query: str = Field(description="The search that opens the full result.")


class SignalsResponse(_Out):
    """Months outside the expected range. In ward order: no position, no score."""

    rule: str
    signals: list[Signal]
    note: str | None = Field(description="Set when nothing stands out.")
    sources: list[str]
    limitations: list[str] = Field(min_length=1)

    @model_validator(mode="after")
    def _says_when_empty(self) -> SignalsResponse:
        if not self.signals and not self.note:
            raise ValueError("an empty list must say that nothing stands out")
        return self


class PlaceSuggestion(_Out):
    place: PlaceRef
    wards: list[str] = Field(description="Wards the place lies in, so places with the same name can be told apart.")
    path: str = Field(description="The page of the website for this place.")


class TopicSuggestion(_Out):
    topic: TopicRef
    covered: bool = Field(description="True when at least one place is covered.")
    path: str


class SuggestionsResponse(_Out):
    places: list[PlaceSuggestion]
    topics: list[TopicSuggestion]


class Suburb(_Out):
    place: PlaceRef
    slug: str
    wards: list[PlaceRef] = Field(description="In ward order.")


class SharedName(_Out):
    name: str = Field(description="A name that people use for more than one place.")
    slug: str
    places: list[PlaceRef] = Field(min_length=2)


class PlacesResponse(_Out):
    suburbs: list[Suburb]
    shared_names: list[SharedName]


class TopicCoverage(_Out):
    topic: TopicRef
    covered_places: int
    places: int
    missing: list[str] = Field(description="What is still needed, most common first.")
    requests: int = Field(description="How many people asked for this topic.")


class CoverageResponse(_Out):
    topics: list[TopicCoverage]
    rows: list[CoverageRow] = Field(description="Empty unless a place or topic was asked for.")


# --- sources and methods --------------------------------------------------------------------------------


class SourcePage(SourceRef):
    """One source of the registry, for its page on the website."""

    licence_status: Literal["allowed", "permission_granted", "permission_pending", "not_reviewed"]
    licence_note: str
    legal_basis: str
    updated: str = Field(description="How often the publisher updates it.")
    geography: str
    time_detail: str
    personal_data: Literal["none", "indirect", "yes"]
    fields: list[str] = Field(description="The columns that we read, with the publisher's names.")
    notes: str
    fetched: datetime | None = Field(description="Null when no file of this source is in this release.")


class SourcesResponse(_Out):
    sources: list[SourcePage]


class MethodPage(_Out):
    pack: str
    version: str
    updated: date
    status: str
    reviewed_by: str | None = Field(description="Null until an expert has passed the method gate.")
    sources: list[str]


class MethodsResponse(_Out):
    methods: list[MethodPage]


SeriesResponse.model_rebuild()
