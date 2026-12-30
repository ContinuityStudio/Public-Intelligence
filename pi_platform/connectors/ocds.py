"""OCDS connector: release packages from an Open Contracting Data Standard API.

`endpoint` is the release list, for example `https://ocds-api.etenders.gov.za/api/OCDSReleases`.
Each fetch reads one window of days, so a long history is loaded over several runs and never held
in memory at once. The watermark is the end of the window, and the next window starts a few days
before it, because publishers add releases late.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Any
from urllib.parse import urlsplit

import httpx

from pi_platform.config import user_agent
from pi_platform.connectors.base import FetchResult, RawPart, RemoteResource
from pi_platform.connectors.retry import get_with_retry
from pi_platform.registry.schema import SourceSpec

VERSION = "ocds@0.1.0"
PAGE_SIZE = 1000
WINDOW_DAYS = 31
OVERLAP_DAYS = 7


class OcdsConnector:
    version = VERSION

    def __init__(
        self,
        client: httpx.Client | None = None,
        retries: int = 3,
        backoff_s: float = 2.0,
        today: date | None = None,
    ):
        self.client = client or httpx.Client(
            timeout=120, headers={"User-Agent": user_agent()}, follow_redirects=True
        )
        self.retries = retries
        self.backoff_s = backoff_s
        self.today = today or datetime.now(UTC).date()

    def discover(self, source: SourceSpec, state: dict[str, Any]) -> list[RemoteResource]:
        first = source.fetch.date_from
        if first is None:
            raise ValueError(f"{source.id}: an ocds source needs fetch.date_from")
        if state.get("where_override"):
            try:
                start, end = (date.fromisoformat(d) for d in state["where_override"].split(".."))
            except ValueError:
                raise ValueError("a bounded ocds fetch is written as 2026-01-01..2026-01-31") from None
            if end < start:
                raise ValueError("the end date is before the start date")
        else:
            start = first
            if state.get("watermark"):
                start = max(first, date.fromisoformat(state["watermark"]) - timedelta(days=OVERLAP_DAYS))
            end = min(start + timedelta(days=WINDOW_DAYS), self.today)
        params = {"dateFrom": start.isoformat(), "dateTo": end.isoformat()}
        return [RemoteResource(source_id=source.id, url=source.endpoint, params=params)]

    def fetch(self, source: SourceSpec, resource: RemoteResource) -> FetchResult:
        window = {k: resource.params[k] for k in ("dateFrom", "dateTo")}
        params: dict[str, Any] | None = {
            "PageNumber": 1,
            "PageSize": source.fetch.page_size or PAGE_SIZE,
            **window,
        }
        url = resource.url
        seen: set[str] = set()
        parts: list[RawPart] = []
        package: dict[str, Any] = {}
        while True:
            resp = get_with_retry(self.client, url, params, self.retries, self.backoff_s)
            package = resp.json()
            if "releases" not in package:
                raise RuntimeError(f"{source.id}: the response is not an OCDS release package")
            releases = package["releases"] or []
            if any(not r.get("ocid") for r in releases):
                raise RuntimeError(f"{source.id}: a release has no ocid")
            parts.append(RawPart(resp.content, "json", str(resp.request.url), resp.status_code, len(releases)))
            seen.add(str(resp.request.url))
            following = (package.get("links") or {}).get("next")
            if not releases or not following:
                break
            if urlsplit(following)[:2] != urlsplit(resource.url)[:2]:
                raise RuntimeError(f"{source.id}: the next page is on another host: {following}")
            if following in seen:
                raise RuntimeError(f"{source.id}: the next page was already read: {following}")
            url, params = following, None

        return FetchResult(
            resource=resource,
            parts=parts,
            connector_version=self.version,
            watermark=window["dateTo"],
            metadata={
                "layer_name": (package.get("publisher") or {}).get("name"),
                "ocds_version": package.get("version"),
                "portal_licence": package.get("license"),
                "publication_policy": package.get("publicationPolicy"),
            },
        )
