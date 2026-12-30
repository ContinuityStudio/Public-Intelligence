"""Indicator contract schema for domains/<product>/contracts/<name>.v<N>.yaml."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

CONTRACT_FILENAME_RE = re.compile(r"^([a-z][a-z0-9_]*)\.v([1-9][0-9]*)\.yaml$")

LogicalColumnType = Literal[
    "str",
    "int",
    "bigint",
    "float",
    "double",
    "bool",
    "date",
    "timestamp",
    "json",
]

# What a reader is told next to every value. A proxy stands in for something we cannot measure.
ContractNature = Literal["measure", "proxy", "experimental"]
ContractStatus = Literal["draft", "published", "deprecated"]


class ContractColumn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    type: LogicalColumnType
    nullable: bool = True
    description: str = ""

    @field_validator("name")
    @classmethod
    def _snake_case(cls, v: str) -> str:
        if not re.fullmatch(r"[a-z][a-z0-9_]*", v):
            raise ValueError("column name must be lower snake_case")
        return v


class ContractSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    version: int = Field(ge=1)
    status: ContractStatus = "draft"
    table: str
    unit_of_analysis: str
    boundary_set: str
    boundary_vintage: str
    period_grain: str
    period_columns: tuple[str, str] | None = None  # a row's first and last date, when it is not `month`
    nature: ContractNature = "measure"
    definition: str
    confidence_field: str
    licence: str
    columns: list[ContractColumn] = Field(min_length=1)

    @field_validator("name")
    @classmethod
    def _name_snake(cls, v: str) -> str:
        if not re.fullmatch(r"[a-z][a-z0-9_]*", v):
            raise ValueError("name must be lower snake_case")
        return v

    @field_validator("table")
    @classmethod
    def _table_non_empty(cls, v: str) -> str:
        clean = v.strip()
        if not clean or not re.fullmatch(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)?", clean):
            raise ValueError("table must be lower snake_case ('table' or 'schema.table')")
        return clean

    @field_validator("unit_of_analysis", "boundary_set", "boundary_vintage", "period_grain", "definition")
    @classmethod
    def _required_text(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("field must not be empty")
        return v.strip()

    @field_validator("licence")
    @classmethod
    def _known_licence(cls, v: str) -> str:
        clean = v.strip()
        if not clean or clean.lower() in {"unknown", "tbd"}:
            raise ValueError("licence must be known; unknown licence blocks publication")
        return clean

    @model_validator(mode="after")
    def _check_columns(self) -> ContractSpec:
        seen: set[str] = set()
        for col in self.columns:
            if col.name in seen:
                raise ValueError(f"duplicate column name: {col.name}")
            seen.add(col.name)
        if self.confidence_field not in seen:
            raise ValueError(f"confidence_field '{self.confidence_field}' must be listed in columns")
        if missing := set(self.period_columns or ()) - seen:
            raise ValueError(f"period_columns not listed in columns: {', '.join(sorted(missing))}")
        return self

    def column_map(self) -> dict[str, LogicalColumnType]:
        return {col.name: col.type for col in self.columns}


def parse_contract_filename(filename: str) -> tuple[str, int]:
    """Extracts (contract_name, version) from '<name>.v<N>.yaml'."""
    match = CONTRACT_FILENAME_RE.fullmatch(filename)
    if not match:
        raise ValueError(f"{filename}: filename must match '<name>.v<N>.yaml' with integer N >= 1")
    return match.group(1), int(match.group(2))


def validate_contract_yaml(path_name: str, raw_text: str) -> ContractSpec:
    """Validates raw YAML text against ContractSpec and filename conventions."""
    expected_name, expected_version = parse_contract_filename(path_name)
    data = yaml.safe_load(raw_text)
    if not isinstance(data, dict):
        raise ValueError(f"{path_name}: contract YAML must be a mapping")
    spec = ContractSpec.model_validate(data)
    if spec.name != expected_name:
        raise ValueError(f"{path_name}: name '{spec.name}' must match filename stem '{expected_name}'")
    if spec.version != expected_version:
        raise ValueError(f"{path_name}: version {spec.version} must match filename version v{expected_version}")
    return spec


def discover_contract_paths(root: Path) -> list[Path]:
    """Finds all YAML files under domains/<product>/contracts/."""
    return sorted(root.glob("*/contracts/*.yaml"))


def load_contracts(root: Path) -> dict[str, ContractSpec]:
    """Loads and validates every contract under root, keyed by '<product>/<name>.v<N>.yaml'."""
    contracts: dict[str, ContractSpec] = {}
    for path in discover_contract_paths(root):
        rel_key = f"{path.parent.parent.name}/{path.name}"
        contracts[rel_key] = validate_contract_yaml(path.name, path.read_text(encoding="utf-8"))
    return contracts
