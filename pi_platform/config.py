"""Paths and settings, read from environment variables with local defaults."""

from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _path(env: str, default: Path) -> str:
    return os.environ.get(env, str(default))


def raw_url() -> str:
    """Root of the raw zone. Local folder by default; any fsspec URL (s3://...) works."""
    return _path("PI_RAW_URL", REPO_ROOT / "data" / "raw")


def lake_url() -> str:
    """Root of the lake (staged Parquet, quarantine)."""
    return _path("PI_LAKE_DIR", REPO_ROOT / "data" / "lake")


def warehouse_path() -> str:
    """DuckDB file shared by Python steps and dbt."""
    return _path("PI_WAREHOUSE", REPO_ROOT / "data" / "warehouse.duckdb")


def registry_dir() -> Path:
    return Path(_path("PI_REGISTRY_DIR", REPO_ROOT / "pi_platform" / "registry" / "sources"))


def registry_drafts_dir() -> Path:
    """Draft entries written by `pi candidates promote`. Never loaded as sources."""
    return Path(_path("PI_REGISTRY_DRAFTS_DIR", REPO_ROOT / "pi_platform" / "registry" / "drafts"))


def licences_path() -> Path:
    return Path(_path("PI_LICENCES", REPO_ROOT / "pi_platform" / "registry" / "licences.yaml"))


def allowlist_path() -> Path:
    """Domains that source discovery may ask, and how often."""
    return Path(_path("PI_ALLOWLIST", REPO_ROOT / "pi_platform" / "candidates" / "allowlist.yaml"))


def domains_dir() -> Path:
    return Path(_path("PI_DOMAINS_DIR", REPO_ROOT / "domains"))


def taxonomy_path() -> Path:
    return Path(_path("PI_TAXONOMY", REPO_ROOT / "taxonomy" / "topics.yaml"))


def graph_curated_dir() -> Path:
    return Path(_path("PI_GRAPH_CURATED_DIR", REPO_ROOT / "graph" / "curated"))


def products_dir() -> Path:
    """Topic pack folders, named <NN>-<pack>."""
    return Path(_path("PI_PRODUCTS_DIR", REPO_ROOT / "docs" / "products"))


def ai_log_path() -> Path:
    """JSON Lines call log for every Claude API call (02 §4). Same access tier as the inputs."""
    return Path(_path("PI_AI_LOG", REPO_ROOT / "data" / "ai" / "calls.jsonl"))


def user_agent() -> str:
    # Generic client name. A project contact address is added once the project owns one.
    return os.environ.get("PI_USER_AGENT", "public-intelligence-pipeline/0.1")
