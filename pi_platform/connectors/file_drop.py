"""File-drop connector: a single file published at a URL or dropped into a local inbox."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import fsspec
import httpx

from pi_platform.config import user_agent
from pi_platform.connectors.base import FetchResult, RawPart, RemoteResource
from pi_platform.registry.schema import SourceSpec

VERSION = "file_drop@0.1.0"


class FileDropConnector:
    version = VERSION

    def __init__(self, client: httpx.Client | None = None):
        self.client = client

    def discover(self, source: SourceSpec, state: dict[str, Any]) -> list[RemoteResource]:
        return [RemoteResource(source_id=source.id, url=source.endpoint)]

    def fetch(self, source: SourceSpec, resource: RemoteResource) -> FetchResult:
        url = resource.url
        ext = Path(url.split("?")[0]).suffix.lstrip(".") or "bin"
        if url.startswith(("http://", "https://")):
            client = self.client or httpx.Client(
                timeout=300, headers={"User-Agent": user_agent()}, follow_redirects=True
            )
            resp = client.get(url)
            resp.raise_for_status()
            part = RawPart(resp.content, ext, str(resp.request.url), resp.status_code)
        else:
            with fsspec.open(url, "rb") as fh:
                part = RawPart(fh.read(), ext, url, 200)
        return FetchResult(resource=resource, parts=[part], connector_version=self.version)
