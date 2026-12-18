"""Raw zone writer. Exact bytes + a manifest (receipt). Never edited after writing.

Layout: {raw}/{source_id}/{fetch_ts}/{sha256}.{ext} and manifest.json.
Bytes are written first, then the manifest; a folder without a manifest is invalid.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import fsspec

from pi_platform.config import raw_url
from pi_platform.connectors.base import FetchResult
from pi_platform.registry.schema import SourceSpec


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass
class WriteOutcome:
    manifest_path: str
    manifest: dict[str, Any]

    @property
    def unchanged(self) -> bool:
        return bool(self.manifest.get("unchanged"))


def _join(*parts: str) -> str:
    return "/".join(p.rstrip("/") for p in parts)


def list_manifests(source_id: str, root: str | None = None) -> list[str]:
    root = root or raw_url()
    fs, base = fsspec.core.url_to_fs(_join(root, source_id))
    if not fs.exists(base):
        return []
    paths = sorted(fs.glob(_join(base, "*", "manifest.json")))
    protocol = fs.protocol if isinstance(fs.protocol, str) else fs.protocol[0]
    return [p if protocol == "file" else f"{protocol}://{p}" for p in paths]


def read_manifest(path: str) -> dict[str, Any]:
    with fsspec.open(path, "r") as fh:
        return json.load(fh)


def latest_manifest(source_id: str, root: str | None = None) -> dict[str, Any] | None:
    paths = list_manifests(source_id, root)
    return read_manifest(paths[-1]) if paths else None


def write_fetch(
    source: SourceSpec, result: FetchResult, root: str | None = None, now: datetime | None = None
) -> WriteOutcome:
    root = root or raw_url()
    fetch_ts = (now or datetime.now(UTC)).strftime("%Y%m%dT%H%M%SZ")
    folder = _join(root, source.id, fetch_ts)
    fs, fpath = fsspec.core.url_to_fs(folder)
    if fs.exists(_join(fpath, "manifest.json")):
        raise FileExistsError(f"Raw folder already has a manifest: {folder}")

    part_hashes = [sha256(p.content) for p in result.parts]
    content_sha = sha256("\n".join(part_hashes).encode())
    previous = latest_manifest(source.id, root)
    unchanged = previous is not None and previous.get("content_sha256") == content_sha

    files = []
    for part, digest in zip(result.parts, part_hashes, strict=True):
        name = f"{digest}.{part.ext}"
        if unchanged:
            prev = next(f for f in previous["files"] if f["sha256"] == digest)
            path = prev["path"]
        else:
            path = _join(folder, name)
            fs.makedirs(fpath, exist_ok=True)
            with fs.open(_join(fpath, name), "wb") as fh:
                fh.write(part.content)
        files.append(
            {
                "path": path,
                "sha256": digest,
                "bytes": len(part.content),
                "url": part.url,
                "http_status": part.http_status,
                "rows": part.rows,
            }
        )

    manifest = {
        "source_id": source.id,
        "fetch_ts": fetch_ts,
        "fetched_at": datetime.strptime(fetch_ts, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC).isoformat(),
        "connector_version": result.connector_version,
        "request": {"url": result.resource.url, "params": result.resource.params},
        "files": files,
        "rows": sum(f["rows"] or 0 for f in files),
        "content_sha256": content_sha,
        "unchanged": unchanged,
        "previous_fetch_ts": previous["fetch_ts"] if previous else None,
        "watermark": result.watermark,
        "licence_snapshot": source.licence,
        "metadata": result.metadata,
    }
    fs.makedirs(fpath, exist_ok=True)
    with fs.open(_join(fpath, "manifest.json"), "w") as fh:
        json.dump(manifest, fh, indent=2, default=str)
    return WriteOutcome(manifest_path=_join(folder, "manifest.json"), manifest=manifest)
