"""Source registry schema. Nothing is fetched without a valid registry entry."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

ColumnType = Literal["str", "int", "float", "datetime_ms", "bool"]


class FetchSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schedule: str | None = Field(None, description="Cron expression; generates the Dagster schedule.")
    where: str = "1=1"
    incremental_key: str | None = None
    order_key: str = "ObjectId"
    format: Literal["json", "geojson"] = "json"
    out_sr: int | None = None
    page_size: int | None = None
    return_geometry: bool = False
    date_from: date | None = Field(None, description="First day to fetch. Needed by ocds.")


class StagingSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    columns: dict[str, str] = Field(default_factory=dict, description="source name -> staged name")
    types: dict[str, ColumnType] = Field(default_factory=dict, description="staged name -> type")
    keep_geometry: bool = False
    osm_tags: dict[str, list[str]] = Field(
        default_factory=dict, description='OSM tag -> values to keep, or ["*"] for every value. Needed by osm.'
    )


class SourceSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    publisher: str
    connector: Literal["arcgis_rest", "ckan", "file_drop", "ocds", "osm"]
    endpoint: str
    item_id: str | None = None
    licence: str
    legal_basis: str
    cadence: str
    geography: str
    temporal_grain: str
    personal_data: Literal["none", "indirect", "yes"]
    sensitivity: Literal["public", "restricted"]
    owner_domain: str
    evidence_kind: Literal["verified", "reported", "estimate", "inference"]
    boundary_vintage: str | None = None
    fetch: FetchSpec = Field(default_factory=FetchSpec)
    staging: StagingSpec = Field(default_factory=StagingSpec)
    quality_notes: str = ""

    @field_validator("id")
    @classmethod
    def _snake(cls, v: str) -> str:
        if not v.replace("_", "").isalnum() or v.lower() != v:
            raise ValueError("id must be lower snake_case")
        return v

    @field_validator("licence")
    @classmethod
    def _licence_known(cls, v: str) -> str:
        if not v.strip() or v.strip().lower() in {"unknown", "tbd"}:
            raise ValueError("licence must be known; unknown licence blocks the source")
        return v
