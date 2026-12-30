"""Maps a source's complaint types to topics (SEED-03). The rules live in taxonomy/*.yaml."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

UNMAPPED = "unmapped"


class UnknownType(KeyError):
    """No rule matches the complaint type. Add one; never guess a topic."""


class Rule(BaseModel):
    model_config = ConfigDict(extra="forbid")

    topic: str
    prefixes: list[str] = Field(min_length=1)
    reason: str = ""

    @model_validator(mode="after")
    def _unmapped_needs_a_reason(self) -> Rule:
        if self.topic == UNMAPPED and not self.reason.strip():
            raise ValueError("an unmapped rule needs a reason")
        return self


class TypeMap(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int
    rules: list[Rule] = Field(min_length=1)

    @model_validator(mode="after")
    def _no_repeated_prefix(self) -> TypeMap:
        seen: set[str] = set()
        for prefix in (p.casefold() for r in self.rules for p in r.prefixes):
            if prefix in seen:
                raise ValueError(f"prefix listed twice: {prefix!r}")
            seen.add(prefix)
        return self

    def rule_for(self, complaint_type: str) -> Rule:
        text = complaint_type.casefold()
        matches = [(len(p), r) for r in self.rules for p in r.prefixes if text.startswith(p.casefold())]
        if not matches:
            raise UnknownType(complaint_type)
        return max(matches, key=lambda m: m[0])[1]


def load_type_map(path: Path) -> TypeMap:
    return TypeMap.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
