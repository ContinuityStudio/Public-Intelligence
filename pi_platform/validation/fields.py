"""Schema-change alert: compare a source's published fields with the registry and the last fetch.

A field the registry maps under `staging.columns` that is missing from the new fetch fails the
run before anything is written to the raw zone. Fields that appear or disappear without being
mapped are recorded in the manifest, and the run continues.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

from pi_platform.registry.schema import SourceSpec


@dataclass
class FieldDiff:
    added: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    missing_mapped: list[str] = field(default_factory=list)
    previous_fetch_ts: str | None = None

    @property
    def changed(self) -> bool:
        return bool(self.added or self.removed or self.missing_mapped)

    def as_dict(self) -> dict:
        return asdict(self)


class SchemaChanged(RuntimeError):
    """A mapped source field is missing. The registry entry must be updated before the next run."""

    def __init__(self, source_id: str, diff: FieldDiff):
        self.source_id = source_id
        self.diff = diff
        super().__init__(_message(source_id, diff))


def diff_fields(
    source: SourceSpec, current: list[str], previous: list[str] | None, previous_fetch_ts: str | None = None
) -> FieldDiff:
    cur = set(current)
    prev = set(previous) if previous is not None else None
    return FieldDiff(
        added=sorted(cur - prev) if prev is not None else [],
        removed=sorted(prev - cur) if prev is not None else [],
        missing_mapped=sorted(set(source.staging.columns) - cur),
        previous_fetch_ts=previous_fetch_ts,
    )


def check_fields(
    source: SourceSpec, current: list[str] | None, previous: list[str] | None, previous_fetch_ts: str | None = None
) -> FieldDiff | None:
    """Return the diff, or None if the connector reports no field list. Raise if a mapped field is gone."""
    if current is None:
        return None
    diff = diff_fields(source, current, previous, previous_fetch_ts)
    if diff.missing_mapped:
        raise SchemaChanged(source.id, diff)
    return diff


def _message(source_id: str, diff: FieldDiff) -> str:
    since = f" since the fetch at {diff.previous_fetch_ts}" if diff.previous_fetch_ts else ""
    lines = [f"Schema change in {source_id}: mapped field(s) missing{since}: {', '.join(diff.missing_mapped)}."]
    if diff.added:
        lines.append(f"New field(s): {', '.join(diff.added)}.")
        if len(diff.missing_mapped) == 1 and len(diff.added) == 1:
            lines.append(f"Possible rename: {diff.missing_mapped[0]} -> {diff.added[0]}.")
    if diff.removed and set(diff.removed) != set(diff.missing_mapped):
        lines.append(f"All removed field(s): {', '.join(diff.removed)}.")
    lines.append(
        f"Nothing was written. Check the source, then update staging.columns in "
        f"pi_platform/registry/sources/{source_id}.yaml."
    )
    return "\n".join(lines)
