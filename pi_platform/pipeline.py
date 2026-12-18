"""Fetch and stage one registered source. Used by the CLI and by Dagster assets."""

from __future__ import annotations

from typing import Any

from pi_platform.connectors import connector_for
from pi_platform.registry.loader import get_source
from pi_platform.registry.schema import SourceSpec
from pi_platform.staging.stage import StageOutcome, stage_manifest
from pi_platform.storage.raw import WriteOutcome, latest_manifest, list_manifests, read_manifest, write_fetch
from pi_platform.validation.fields import check_fields


def incremental_watermark(source_id: str, raw_root: str | None = None) -> Any:
    """Watermark from the newest unbounded fetch. Bounded backfills never advance it."""
    for path in reversed(list_manifests(source_id, raw_root)):
        m = read_manifest(path)
        if m["request"]["params"].get("mode") != "bounded" and m.get("watermark") is not None:
            return m["watermark"]
    return None


def fetch_source(
    source: SourceSpec | str,
    where_override: str | None = None,
    connector=None,
    raw_root: str | None = None,
) -> WriteOutcome:
    source = get_source(source) if isinstance(source, str) else source
    connector = connector or connector_for(source.connector)
    state: dict[str, Any] = {"where_override": where_override}
    if not where_override:
        state["watermark"] = incremental_watermark(source.id, raw_root)
    resources = connector.discover(source, state)
    if len(resources) != 1:
        raise NotImplementedError("Phase 0 handles one resource per source")
    resource = resources[0]
    if where_override:
        mode = "bounded"
    else:
        mode = "incremental" if state.get("watermark") is not None else "full"
    resource.params["mode"] = mode
    result = connector.fetch(source, resource)
    previous = latest_manifest(source.id, raw_root)
    diff = check_fields(  # raises SchemaChanged before anything is written
        source,
        result.metadata.get("layer_fields"),
        (previous or {}).get("metadata", {}).get("layer_fields"),
        (previous or {}).get("fetch_ts"),
    )
    if diff is not None:
        result.metadata["field_changes"] = diff.as_dict()
    return write_fetch(source, result, root=raw_root)


def stage_latest(source: SourceSpec | str, raw_root: str | None = None, lake: str | None = None) -> StageOutcome:
    source = get_source(source) if isinstance(source, str) else source
    paths = list_manifests(source.id, raw_root)
    if not paths:
        raise FileNotFoundError(f"No raw fetch for {source.id}")
    return stage_manifest(source, read_manifest(paths[-1]), lake=lake)
