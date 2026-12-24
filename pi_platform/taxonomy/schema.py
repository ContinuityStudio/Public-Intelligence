"""Topic taxonomy schema: topic and topic_indicator (01 §5.7), kept as YAML in the repo."""

from __future__ import annotations

import re
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

NON_WORD = re.compile(r"[\W_]+")
SNAKE = re.compile(r"[a-z][a-z0-9_]*")
PACK = re.compile(r"[a-z][a-z0-9-]*")
CONTRACT_REF = re.compile(r"[a-z][a-z0-9_-]*/[a-z][a-z0-9_]*")


def normalise_term(term: str) -> str:
    """The form used to compare synonyms: case folded, with every run of punctuation,
    underscores and whitespace turned into one space, so 'load-shedding' and
    'load shedding' compare equal."""
    return NON_WORD.sub(" ", term.casefold()).strip()


class Topic(BaseModel):
    model_config = ConfigDict(extra="forbid")

    topic_id: str
    label: str
    parent_id: str | None = None
    topic_pack: str
    synonyms: list[str] = Field(default_factory=list)

    @field_validator("topic_id")
    @classmethod
    def _snake(cls, v: str) -> str:
        if not SNAKE.fullmatch(v):
            raise ValueError("topic_id must be lower snake_case")
        return v

    @field_validator("label")
    @classmethod
    def _label(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("label must not be empty")
        return v.strip()

    @field_validator("topic_pack")
    @classmethod
    def _pack(cls, v: str) -> str:
        if not PACK.fullmatch(v):
            raise ValueError("topic_pack must be a lower-case pack slug, e.g. 'infrastructure'")
        return v

    @field_validator("synonyms")
    @classmethod
    def _synonyms(cls, v: list[str]) -> list[str]:
        if any(not s.strip() for s in v):
            raise ValueError("synonyms must not be empty strings")
        return [s.strip() for s in v]


class TopicIndicator(BaseModel):
    """Links a topic to one version of an indicator contract in domains/<pack>/contracts/."""

    model_config = ConfigDict(extra="forbid")

    topic_id: str
    indicator_contract: str = Field(
        description="'<product>/<contract name>', e.g. 'infrastructure/water_fault_reports'"
    )
    version: int = Field(ge=1)

    @field_validator("indicator_contract")
    @classmethod
    def _ref(cls, v: str) -> str:
        if not CONTRACT_REF.fullmatch(v):
            raise ValueError("indicator_contract must be '<product>/<contract name>'")
        return v

    def contract_path(self, domains_root: Path) -> Path:
        product, name = self.indicator_contract.split("/", 1)
        return domains_root / product / "contracts" / f"{name}.v{self.version}.yaml"


class Taxonomy(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(ge=1)
    topics: list[Topic] = Field(min_length=1)
    topic_indicators: list[TopicIndicator] = Field(default_factory=list)

    def by_id(self) -> dict[str, Topic]:
        return {t.topic_id: t for t in self.topics}


def load_taxonomy(path: Path) -> Taxonomy:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path.name}: taxonomy YAML must be a mapping")
    return Taxonomy.model_validate(data)
