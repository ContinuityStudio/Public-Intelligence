"""ArcGIS REST FeatureServer layer connector.

Pages with keyset paging on the order key (ObjectId > last), which stays correct while the
layer is being edited, unlike offset paging.
"""

from __future__ import annotations

import json
import time
from datetime import UTC, datetime
from typing import Any

import httpx

from pi_platform.config import user_agent
from pi_platform.connectors.base import FetchResult, RawPart, RemoteResource
from pi_platform.registry.schema import SourceSpec

VERSION = "arcgis_rest@0.1.0"


def _ts_literal(ms: int) -> str:
    dt = datetime.fromtimestamp(ms / 1000, tz=UTC)
    return f"TIMESTAMP '{dt:%Y-%m-%d %H:%M:%S}'"


class ArcGISRestConnector:
    version = VERSION

    def __init__(self, client: httpx.Client | None = None, retries: int = 3, backoff_s: float = 2.0):
        self.client = client or httpx.Client(
            timeout=120, headers={"User-Agent": user_agent()}, follow_redirects=True
        )
        self.retries = retries
        self.backoff_s = backoff_s

    # --- contract -------------------------------------------------------------------------
    def discover(self, source: SourceSpec, state: dict[str, Any]) -> list[RemoteResource]:
        where = state.get("where_override") or source.fetch.where
        key = source.fetch.incremental_key
        if key and state.get("watermark") is not None and not state.get("where_override"):
            # >= keeps rows edited at the boundary; staged/harmonised dedupe the overlap.
            where = f"({where}) AND {key} >= {_ts_literal(int(state['watermark']))}"
        return [RemoteResource(source_id=source.id, url=source.endpoint, params={"where": where})]

    def fetch(self, source: SourceSpec, resource: RemoteResource) -> FetchResult:
        layer = self._get_json(resource.url, {"f": "json"})
        page_size = source.fetch.page_size or int(layer.get("maxRecordCount") or 1000)
        order_key = source.fetch.order_key
        fmt = source.fetch.format
        base_where = resource.params["where"]

        parts: list[RawPart] = []
        last_id: int | None = None
        watermark: int | None = None
        while True:
            where = base_where if last_id is None else f"({base_where}) AND {order_key} > {last_id}"
            params = {
                "where": where,
                "outFields": "*",
                "orderByFields": f"{order_key} ASC",
                "resultRecordCount": page_size,
                "returnGeometry": str(source.fetch.return_geometry).lower(),
                "f": fmt,
            }
            if source.fetch.out_sr:
                params["outSR"] = source.fetch.out_sr
            resp = self._get(f"{resource.url}/query", params)
            payload = resp.json()
            if "error" in payload:
                raise RuntimeError(f"ArcGIS error for {source.id}: {payload['error']}")
            feats = payload.get("features", [])
            attrs = [f.get("attributes") or f.get("properties") or {} for f in feats]
            parts.append(
                RawPart(
                    content=resp.content,
                    ext="geojson" if fmt == "geojson" else "json",
                    url=str(resp.request.url),
                    http_status=resp.status_code,
                    rows=len(feats),
                )
            )
            key = source.fetch.incremental_key
            if key:
                vals = [a.get(key) for a in attrs if a.get(key) is not None]
                if vals:
                    watermark = max([watermark or 0, *vals])
            if not feats or len(feats) < page_size and not payload.get("exceededTransferLimit"):
                break
            last_id = max(int(a[order_key]) for a in attrs)

        return FetchResult(
            resource=resource,
            parts=parts,
            connector_version=self.version,
            watermark=watermark,
            metadata={
                "layer_name": layer.get("name"),
                # None when the layer reports no field list, so the schema-change check is skipped.
                "layer_fields": [f["name"] for f in layer["fields"]] if layer.get("fields") else None,
                "max_record_count": layer.get("maxRecordCount"),
                "edit_info": layer.get("editingInfo"),
            },
        )

    # --- http -----------------------------------------------------------------------------
    def _get(self, url: str, params: dict[str, Any]) -> httpx.Response:
        err: Exception | None = None
        for attempt in range(self.retries):
            try:
                resp = self.client.get(url, params=params)
                resp.raise_for_status()
                return resp
            except (httpx.HTTPError, json.JSONDecodeError) as e:  # noqa: PERF203
                err = e
                if attempt < self.retries - 1:
                    time.sleep(self.backoff_s * (attempt + 1))
        raise RuntimeError(f"GET {url} failed after {self.retries} attempts: {err}")

    def _get_json(self, url: str, params: dict[str, Any]) -> dict[str, Any]:
        return self._get(url, params).json()
