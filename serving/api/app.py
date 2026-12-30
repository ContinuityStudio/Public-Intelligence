"""Read-only API over the latest release (PLT-06).

    uv run uvicorn serving.api.app:create_app --factory

PI_WAREHOUSE names the DuckDB file. PI_API_PREVIEW=1 also shows drafts that have not passed their
gates; never set it on a public server. The docs are at /docs.

PI_SEARCH_AI=1 lets a model interpret searches, and PI_SEARCH_SUMMARY=1 also lets it write summaries.
Both cost money per search, need Claude API credentials and need a rate limit in front of the server.
Without them, keyword rules interpret searches and no summary is written.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterator
from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated
from urllib.parse import parse_qsl

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import RedirectResponse
from pydantic import ValidationError

from ai.client import AIClient
from ai.query.interpret import interpret
from pi_platform.config import taxonomy_path, warehouse_path
from pi_platform.coverage.store import CoverageError, check_all
from pi_platform.gazetteer.store import GazetteerError
from pi_platform.gazetteer.suggest import build_index
from pi_platform.geo.ward_shapes import WardShapeError, ward_shapes
from pi_platform.taxonomy.schema import load_taxonomy
from serving.api import about, screens
from serving.api import models as m
from serving.api.comparison import area, comparison, ward_months
from serving.api.connections import NotReady, connections
from serving.api.coverage import coverage
from serving.api.events import events
from serving.api.explanations import explanations
from serving.api.limits import RateLimit
from serving.api.places import NOT_UNDERSTOOD, Places, request_text, topic_path
from serving.api.privacy import clean_access_log
from serving.api.proof import corrections, one_claim, proof
from serving.api.search import search
from serving.api.series import figure_proof, series, signals
from serving.api.store import NotFound, Rules, Store, open_warehouse, queue_correction, queue_coverage_request

MAX_BODY = 10_000
WARDS_CACHE = "public, max-age=86400"  # wards change once in five years


def _store(request: Request) -> Iterator[Store]:
    """A cursor per request: DuckDB connections are not shared between threads."""
    cursor = request.app.state.con.cursor()
    try:
        yield Store(cursor, rules=request.app.state.rules)
    except NotFound as exc:
        raise HTTPException(404, str(exc)) from exc
    finally:
        cursor.close()


StoreDep = Annotated[Store, Depends(_store)]
Limit = Annotated[int, Query(ge=1, le=5000)]
Offset = Annotated[int, Query(ge=0)]


def _limit_posts(request: Request) -> None:
    wait = request.app.state.post_limit.allow(request.client.host if request.client else "")
    if wait:
        raise HTTPException(429, "too many requests; please try again later", headers={"Retry-After": str(wait)})


def _places(request: Request) -> Places:
    if request.app.state.places is None:
        raise HTTPException(503, "places are not ready on this server")
    return request.app.state.places


def _to_site(path: str) -> RedirectResponse:
    """To a page of the website. PI_SITE_URL is only needed when the API has its own address."""
    return RedirectResponse(os.environ.get("PI_SITE_URL", "").rstrip("/") + path, status_code=303)


def create_app(warehouse: str | None = None, preview: bool | None = None, ai: AIClient | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.con = open_warehouse(warehouse or warehouse_path())
        # The warehouse is read-only here, so coverage cannot change while the server runs.
        app.state.coverage = check_all(app.state.con)
        app.state.wards = None
        app.state.rules = Rules(app.state.preview)
        app.state.topics = load_taxonomy(taxonomy_path()).topics
        try:
            app.state.suggest = build_index(app.state.con, app.state.topics)
            app.state.places = Places(app.state.con)
        except GazetteerError:  # `pi gazetteer build` has not run; the endpoints then answer 503
            app.state.suggest = app.state.places = None
        clean_access_log()
        yield
        app.state.con.close()

    app = FastAPI(
        title="Public Intelligence API",
        version="0.1.0",
        description="Findings about public services in Cape Town. Every finding carries its sources, dates, "
        "coverage, definitions, limitations and confidence.",
        lifespan=lifespan,
    )
    app.state.post_limit = RateLimit(per_sender=10, overall=300, seconds=600)
    summaries = os.environ.get("PI_SEARCH_SUMMARY") == "1"
    if ai is None and (summaries or os.environ.get("PI_SEARCH_AI") == "1"):
        ai = AIClient()
    app.state.preview = os.environ.get("PI_API_PREVIEW") == "1" if preview is None else preview

    app.add_middleware(GZipMiddleware, minimum_size=1000)

    @app.middleware("http")
    async def limit_body(request: Request, call_next):
        from fastapi.responses import JSONResponse

        length = request.headers.get("content-length", "0")
        if request.method == "POST" and (not length.isdigit() or int(length) > MAX_BODY
                                         or "transfer-encoding" in request.headers):
            return JSONResponse({"detail": "request body too large or of unknown length"}, status_code=413)
        return await call_next(request)

    @app.get("/indicators")
    def list_indicators(store: StoreDep) -> list[m.IndicatorSummary]:
        return store.list_indicators()

    @app.get("/indicators/{contract}")
    def get_indicator(
        store: StoreDep, contract: str, place_id: str | None = None, start: date | None = None,
        end: date | None = None, limit: Limit = 1000, offset: Offset = 0,
    ) -> m.IndicatorResponse:
        """One indicator, for example `water_fault_reports.v1`."""
        return store.indicator(contract, place_id, start, end, limit, offset)

    @app.get("/claims")
    def get_claims(
        store: StoreDep, place_id: str | None = None, domain: str | None = None,
        limit: Limit = 100, offset: Offset = 0,
    ) -> m.ClaimsResponse:
        """Current claims. A corrected claim replaces the one it supersedes."""
        return store.claims(place_id, domain, limit=limit, offset=offset)

    @app.get("/claims/{claim_id}")
    def get_claim(store: StoreDep, claim_id: int) -> m.ClaimOut:
        """One current claim. For a corrected claim, the 404 message names the claim that replaced it."""
        return one_claim(store, claim_id)

    @app.get("/claims/{claim_id}/proof")
    def get_proof(store: StoreDep, claim_id: int) -> screens.ProofResponse:
        """How to check a claim: its rows, the records left after each cleaning step, what is missing, and
        every earlier version with the reason for the change."""
        one_claim(store, claim_id)
        return proof(store, claim_id)

    @app.get("/corrections")
    def get_corrections(store: StoreDep, limit: Limit = 100, offset: Offset = 0) -> screens.CorrectionsResponse:
        """Published corrections, newest first. Reports from readers are not listed here."""
        return corrections(store, limit, offset)

    @app.get("/sources")
    def get_sources(store: StoreDep) -> screens.SourcesResponse:
        """Every source in the registry: who publishes it, its licence, what we read, and when we fetched it."""
        return about.sources(store)

    @app.get("/methods")
    def get_methods() -> screens.MethodsResponse:
        """The method of each topic: its version, and who reviewed it. The text is in the topic's methods.md."""
        return about.methods()

    @app.get("/search")
    def get_search(
        request: Request, store: StoreDep, q: Annotated[str, Query(min_length=2, max_length=300)],
        lens: m.Lens = "citizen",
    ) -> m.SearchResponse:
        """What we know about a place and a topic, for example `water leaks in Ward 61`.

        `claims` are verified findings. `candidates` are sources nobody has checked: show them apart.
        `lens` changes `presentation` only. When nothing is covered, `not_covered_yet` says why.
        """
        try:
            return search(store, q, lens, request.app.state.coverage, ai, summaries)
        except GazetteerError as exc:  # `pi gazetteer build` has not run on this warehouse
            raise HTTPException(503, "search is not ready on this server") from exc

    @app.get("/series")
    def get_series(store: StoreDep, place_id: str) -> screens.SeriesResponse:
        """One ward, month by month, per measure group, with the expected range. A month without reports is 0;
        a hidden or missing number says so."""
        return series(store, place_id)

    @app.get("/series/proof")
    def get_figure_proof(store: StoreDep, place_id: str, measure_group: str) -> screens.FigureProof:
        """How to check the monthly figures of one ward and one kind of report."""
        return figure_proof(store, place_id, measure_group)

    @app.get("/signals")
    def get_signals(store: StoreDep) -> screens.SignalsResponse:
        """Wards with unusual reporting now, in ward order. Not a ranking. `rule` says how they are chosen."""
        return signals(store)

    @app.get("/comparison")
    def get_comparison(store: StoreDep, measure_group: str, month: date | None = None) -> screens.ComparisonResponse:
        """Every ward against its own expected level in one month, in ward order. Not a ranking.

        `month` is the first day of a month. Without it you get the latest settled month.
        """
        return comparison(store, measure_group, month)

    @app.get("/ward-months")
    def get_ward_months(
        store: StoreDep, measure_group: str, months: Annotated[int, Query(ge=1, le=60)] = 36,
    ) -> screens.WardMonthsResponse:
        """Every ward in each of the newest months, for a map that moves through time. Not a ranking."""
        return ward_months(store, measure_group, months)

    @app.get("/areas")
    def get_areas(store: StoreDep, place_id: str, measure_group: str) -> screens.AreaResponse:
        """Reports per small area in and around one ward, for the newest half year."""
        return area(store, place_id, measure_group)

    @app.get("/events")
    def get_events(
        store: StoreDep, place_id: str, topic_id: str | None = None, start: date | None = None,
        end: date | None = None,
    ) -> screens.EventsResponse:
        """City works and news near a place, by date. `candidates` are events that nobody has checked.

        Events are not findings. Nothing here says that an event changed the number of reports.
        """
        return events(store, place_id, topic_id, start, end)

    @app.get("/explanations")
    def get_explanations(store: StoreDep, place_id: str, measure_group: str) -> screens.ExplanationResponse:
        """What fixed checks say about a ward that stands out. They never state a cause.

        404 when the ward does not stand out, and in public until an expert has approved the rules.
        """
        return explanations(store, place_id, measure_group)

    @app.get("/connections")
    def get_connections(
        request: Request, store: StoreDep, claim_id: int | None = None, place_id: str | None = None,
        topic_id: str | None = None, limit: Annotated[int, Query(ge=5, le=100)] = 40,
    ) -> screens.ConnectionsResponse:
        """What a finding is linked to. Give `claim_id`, or `place_id` and `topic_id`.

        Every link has its evidence and says what it does not show. `left_out` counts what did not fit.
        """
        if (claim_id is None) == (place_id is None) or (place_id is None) != (topic_id is None):
            raise HTTPException(422, "give claim_id, or place_id and topic_id")
        try:
            return connections(store, request.app.state.coverage, claim_id=claim_id, place_id=place_id,
                               topic_id=topic_id, limit=limit)
        except NotReady as exc:
            raise HTTPException(503, "connections are not ready on this server") from exc

    @app.get("/wards", response_class=Response, responses={200: {"content": {"application/geo+json": {}}}})
    def get_wards(request: Request, store: StoreDep) -> Response:
        """The wards of the newest delimitation as GeoJSON, simplified for drawing a map.

        Do not use these shapes to decide which ward an address is in.
        """
        if request.app.state.wards is None:
            try:
                shapes = ward_shapes(store.con)
            except WardShapeError as exc:
                raise HTTPException(503, "the ward map is not ready on this server") from exc
            request.app.state.wards = json.dumps(shapes, separators=(",", ":"), ensure_ascii=False).encode()
        return Response(request.app.state.wards, media_type="application/geo+json",
                        headers={"Cache-Control": WARDS_CACHE})

    @app.get("/suggestions")
    def get_suggestions(
        request: Request, response: Response, q: Annotated[str, Query(min_length=1, max_length=100)],
        limit: Annotated[int, Query(ge=1, le=20)] = 8,
    ) -> screens.SuggestionsResponse:
        """Wards, suburbs and topics that match what was typed so far. Uses no AI and keeps nothing.

        `limit` counts places and topics apart. The wards tell places with the same name apart.
        """
        index = request.app.state.suggest
        if index is None:
            raise HTTPException(503, "suggestions are not ready on this server")
        response.headers["Cache-Control"] = "no-store"
        places = request.app.state.places
        covered = {r.topic_id for r in request.app.state.coverage if r.covered}
        labels = {t.topic_id: t.label for t in request.app.state.topics}
        return screens.SuggestionsResponse(
            places=[screens.PlaceSuggestion(
                place=m.PlaceRef(place_id=p.place_id, place_type=p.place_type, name=p.name), wards=list(p.wards),
                path=places.path(p.place_id),
            ) for p in index.find_places(q, limit)],
            topics=[screens.TopicSuggestion(topic=m.TopicRef(topic_id=t, label=labels[t]), covered=t in covered,
                                            path=topic_path(t))
                    for t in index.find_topics(q, limit)],
        )

    @app.get("/places")
    def get_places(request: Request) -> screens.PlacesResponse:
        """Every suburb with its wards, and the names that people use for more than one place."""
        return _places(request).response()

    @app.get("/find", status_code=303, response_class=RedirectResponse)
    def find(
        request: Request, store: StoreDep, q: Annotated[str, Query(max_length=300)] = "",
        topic_id: Annotated[str, Query(max_length=60)] = "", place: Annotated[str, Query(max_length=200)] = "",
    ) -> RedirectResponse:
        """The search form of the website, for use without JavaScript. Sends the reader to a page.

        Give `q`, or pick a topic and type a place.
        """
        places = _places(request)
        if not q.strip():
            label = next((t.label for t in request.app.state.topics if t.topic_id == topic_id), "")
            q = " in ".join(x for x in (label, place.strip()) if x)
        path = places.answer(interpret(store.con, q, ai)) if q.strip() else NOT_UNDERSTOOD
        return _to_site(path)

    @app.post("/ask", status_code=303, response_class=RedirectResponse, dependencies=[Depends(_limit_posts)])
    async def ask(request: Request, store: StoreDep) -> RedirectResponse:
        """The "Ask for this" form. The same as POST /coverage-requests, for use without JavaScript."""
        form = dict(parse_qsl((await request.body()).decode("utf-8", "replace"), max_num_fields=10))
        labels = {t.topic_id: t.label for t in request.app.state.topics}
        if form.get("topic_id") not in labels:
            raise HTTPException(422, "unknown topic")
        label = labels[form["topic_id"]]
        queue_coverage_request(store.con, m.CoverageRequestIn(query=request_text(form, label),
                                                              topic_id=form["topic_id"]))
        return _to_site("/ask/thanks/")

    @app.post("/report", status_code=303, response_class=RedirectResponse, dependencies=[Depends(_limit_posts)])
    async def report(request: Request) -> RedirectResponse:
        """The "Report a mistake" form. The same as POST /corrections, for use without JavaScript."""
        form = dict(parse_qsl((await request.body()).decode("utf-8", "replace"), max_num_fields=10))
        try:
            body = m.CorrectionIn(about=form.get("about", "other"), ref=form.get("ref") or None,
                                  message=form.get("message", "").strip())
        except ValidationError as exc:
            raise HTTPException(422, "please write 10 to 2000 characters") from exc
        queue_correction(body)
        return _to_site("/report/thanks/")

    @app.get("/coverage")
    def get_coverage(
        request: Request, store: StoreDep, place_id: str | None = None, topic_id: str | None = None,
    ) -> screens.CoverageResponse:
        """What is covered per topic, what is still missing, and how many people asked for it.

        Give `place_id` or `topic_id` to get a row per place and topic as well.
        """
        return coverage(store, request.app.state.coverage, place_id, topic_id)

    @app.post("/coverage-requests", status_code=202, dependencies=[Depends(_limit_posts)])
    def post_coverage_request(store: StoreDep, body: m.CoverageRequestIn) -> m.CoverageRequestOut:
        """Asks us to cover something. Only the search, the place and the topic are kept, never who asked."""
        try:
            return queue_coverage_request(store.con, body)
        except CoverageError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/corrections", status_code=202, dependencies=[Depends(_limit_posts)])
    def post_correction(body: m.CorrectionIn) -> m.CorrectionOut:
        """Reports an error. It goes to a review queue and changes nothing by itself."""
        return queue_correction(body)

    return app
