"""Connector contract. Connectors fetch bytes; they never write to staged."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from pi_platform.registry.schema import SourceSpec


@dataclass
class RemoteResource:
    source_id: str
    url: str
    params: dict[str, Any] = field(default_factory=dict)


@dataclass
class RawPart:
    """One downloaded payload, exactly as received."""

    content: bytes
    ext: str
    url: str
    http_status: int
    rows: int | None = None


@dataclass
class FetchResult:
    resource: RemoteResource
    parts: list[RawPart]
    connector_version: str
    watermark: Any = None  # max incremental-key value seen, for the next run
    metadata: dict[str, Any] = field(default_factory=dict)


class Connector(Protocol):
    version: str

    def discover(self, source: SourceSpec, state: dict[str, Any]) -> list[RemoteResource]: ...

    def fetch(self, source: SourceSpec, resource: RemoteResource) -> FetchResult: ...
