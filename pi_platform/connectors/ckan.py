"""CKAN connector: one resource of a CKAN portal.

`endpoint` is the portal's action API, for example `https://data.example.org/api/3/action`, and
`item_id` is the resource ID. A resource in the portal's datastore is read as rows, in pages.
Any other resource is downloaded as the file it is.
"""

from __future__ import annotations

import csv
import io
from typing import Any

import httpx

from pi_platform.config import user_agent
from pi_platform.connectors.base import FetchResult, RawPart, RemoteResource
from pi_platform.connectors.retry import get_with_retry
from pi_platform.registry.schema import SourceSpec

VERSION = "ckan@0.1.0"
PAGE_SIZE = 5000


def decode_csv(content: bytes) -> str:
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return content.decode("cp1252")


class CkanConnector:
    version = VERSION

    def __init__(self, client: httpx.Client | None = None, retries: int = 3, backoff_s: float = 2.0):
        self.client = client or httpx.Client(
            timeout=120, headers={"User-Agent": user_agent()}, follow_redirects=True
        )
        self.retries = retries
        self.backoff_s = backoff_s

    def discover(self, source: SourceSpec, state: dict[str, Any]) -> list[RemoteResource]:
        if not source.item_id:
            raise ValueError(f"{source.id}: a ckan source needs item_id, the resource ID")
        if state.get("where_override"):
            raise ValueError(f"{source.id}: a ckan source has no bounded fetch")
        url = source.endpoint.rstrip("/")
        return [RemoteResource(source_id=source.id, url=url, params={"resource_id": source.item_id})]

    def fetch(self, source: SourceSpec, resource: RemoteResource) -> FetchResult:
        rid = resource.params["resource_id"]
        info = self._action(source, resource.url, "resource_show", {"id": rid})[0]["result"]
        package = self._action(source, resource.url, "package_show", {"id": info["package_id"]})[0]["result"]
        if info.get("datastore_active"):
            parts, fields = self._rows(source, resource.url, rid)
        else:
            parts, fields = self._file(info)
        return FetchResult(
            resource=resource,
            parts=parts,
            connector_version=self.version,
            metadata={
                "layer_name": info.get("name"),
                # None when the format has no header we can read, so the schema-change check is skipped.
                "layer_fields": fields,
                "resource_modified": info.get("last_modified") or info.get("metadata_modified"),
                "portal_hash": info.get("hash"),
                "dataset": package.get("name"),
                "dataset_modified": package.get("metadata_modified"),
                # What the portal says today. The registry entry stays the authority.
                "portal_licence": package.get("license_id"),
            },
        )

    def _rows(self, source: SourceSpec, base: str, rid: str) -> tuple[list[RawPart], list[str]]:
        """Datastore rows, ordered by the portal's own row number."""
        size = source.fetch.page_size or PAGE_SIZE
        parts: list[RawPart] = []
        fields: list[str] = []
        got = 0
        total: int | None = None
        while total is None or got < total:
            params = {"resource_id": rid, "limit": size, "offset": got, "sort": "_id asc"}
            payload, resp = self._action(source, base, "datastore_search", params)
            result = payload["result"]
            if total is not None and result["total"] != total:
                raise RuntimeError(f"{source.id}: the row count changed during the fetch. Fetch again.")
            total = result["total"]
            rows = len(result["records"])
            fields = fields or [f["id"] for f in result.get("fields", []) if f["id"] != "_id"]
            if not rows and got < total:
                raise RuntimeError(f"{source.id}: the portal returned {got} of {total} rows")
            parts.append(RawPart(resp.content, "json", str(resp.request.url), resp.status_code, rows))
            got += rows
        return parts, fields

    def _file(self, info: dict[str, Any]) -> tuple[list[RawPart], list[str] | None]:
        resp = get_with_retry(self.client, info["url"], None, self.retries, self.backoff_s)
        ext = "".join(c for c in (info.get("format") or "").lower() if c.isalnum()) or "bin"
        fields = rows = None
        if ext == "csv":
            reader = csv.reader(io.StringIO(decode_csv(resp.content)))
            fields = next(reader, [])
            rows = sum(1 for row in reader if row)
        return [RawPart(resp.content, ext, str(resp.request.url), resp.status_code, rows)], fields

    def _action(
        self, source: SourceSpec, base: str, action: str, params: dict[str, Any]
    ) -> tuple[dict[str, Any], httpx.Response]:
        resp = get_with_retry(self.client, f"{base}/{action}", params, self.retries, self.backoff_s)
        payload = resp.json()
        if not payload.get("success"):
            raise RuntimeError(f"CKAN error for {source.id} in {action}: {payload.get('error')}")
        return payload, resp
