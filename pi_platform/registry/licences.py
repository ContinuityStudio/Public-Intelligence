"""Licence allowlist: every source feeding a release needs an allowed licence or written permission."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, model_validator

from pi_platform.config import licences_path
from pi_platform.registry.schema import SourceSpec

LicenceStatus = Literal["allowed", "permission_granted", "permission_pending"]


class LicenceEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    licence: str
    status: LicenceStatus
    permission: str = ""
    note: str = ""

    @model_validator(mode="after")
    def _permission_recorded(self) -> LicenceEntry:
        if self.status == "permission_granted" and not self.permission.strip():
            raise ValueError(f"'{self.licence}': permission_granted needs `permission` (where it is recorded)")
        return self


def load_licences(path: Path | None = None) -> dict[str, LicenceEntry]:
    path = path or licences_path()
    doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    out: dict[str, LicenceEntry] = {}
    for item in doc.get("licences") or []:
        entry = LicenceEntry.model_validate(item)
        if entry.licence in out:
            raise ValueError(f"{path.name}: licence listed twice: {entry.licence}")
        out[entry.licence] = entry
    return out


def licence_problem(spec: SourceSpec, licences: dict[str, LicenceEntry]) -> str | None:
    """Why this source may not feed a release, or None when it may."""
    entry = licences.get(spec.licence)
    if entry is None:
        return f"source '{spec.id}': licence is not on the allowlist: {spec.licence}"
    if entry.status == "permission_pending":
        return f"source '{spec.id}': written permission is still pending for: {spec.licence}"
    return None
