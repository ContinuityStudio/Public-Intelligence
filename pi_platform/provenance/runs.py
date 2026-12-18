"""transform_run audit table. Every staged/harmonised row points at a run_id here."""

from __future__ import annotations

import json
import subprocess
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

from pi_platform.config import REPO_ROOT, warehouse_path

DDL = """
create schema if not exists audit;
create table if not exists audit.transform_run (
    run_id varchar primary key,
    git_sha varchar,
    step varchar,          -- 'staging' or dbt model name
    source_id varchar,
    started_at timestamptz,
    finished_at timestamptz,
    status varchar,
    params json
);
"""


def git_sha() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, stderr=subprocess.DEVNULL, text=True
        ).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "uncommitted"


def connect(path: str | None = None) -> duckdb.DuckDBPyConnection:
    path = path or warehouse_path()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(path)
    con.execute(DDL)
    return con


class TransformRun:
    def __init__(self, step: str, source_id: str | None, params: dict[str, Any], db: str | None = None):
        self.run_id = str(uuid.uuid4())
        self.step, self.source_id, self.params, self.db = step, source_id, params, db
        self.started_at = datetime.now(UTC)

    def finish(self, status: str, extra: dict[str, Any] | None = None) -> None:
        params = {**self.params, **(extra or {})}
        with connect(self.db) as con:
            con.execute(
                "insert into audit.transform_run values (?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    self.run_id,
                    git_sha(),
                    self.step,
                    self.source_id,
                    self.started_at,
                    datetime.now(UTC),
                    status,
                    json.dumps(params, default=str),
                ],
            )
