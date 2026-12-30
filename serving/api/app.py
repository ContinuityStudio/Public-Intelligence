"""Read-only API over the latest release (PLT-06).

    uv run uvicorn serving.api.app:create_app --factory

PI_WAREHOUSE names the DuckDB file. PI_API_PREVIEW=1 also shows drafts that have not passed their
gates; never set it on a public server. The docs are at /docs.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Request

from pi_platform.config import warehouse_path
from serving.api import models as m
from serving.api.store import NotFound, Store, open_warehouse, queue_correction

MAX_BODY = 10_000


def _store(request: Request) -> Iterator[Store]:
    """A cursor per request: DuckDB connections are not shared between threads."""
    cursor = request.app.state.con.cursor()
    try:
        yield Store(cursor, preview=request.app.state.preview)
    except NotFound as exc:
        raise HTTPException(404, str(exc)) from exc
    finally:
        cursor.close()


StoreDep = Annotated[Store, Depends(_store)]
Limit = Annotated[int, Query(ge=1, le=5000)]
Offset = Annotated[int, Query(ge=0)]


def create_app(warehouse: str | None = None, preview: bool | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.con = open_warehouse(warehouse or warehouse_path())
        yield
        app.state.con.close()

    app = FastAPI(
        title="Public Intelligence API",
        version="0.1.0",
        description="Findings about public services in Cape Town. Every finding carries its sources, dates, "
        "coverage, definitions, limitations and confidence.",
        lifespan=lifespan,
    )
    app.state.preview = os.environ.get("PI_API_PREVIEW") == "1" if preview is None else preview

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

    @app.post("/corrections", status_code=202)
    def post_correction(body: m.CorrectionIn) -> m.CorrectionOut:
        """Reports an error. It goes to a review queue and changes nothing by itself."""
        return queue_correction(body)

    return app
