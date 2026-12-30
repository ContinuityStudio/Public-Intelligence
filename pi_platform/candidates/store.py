"""Candidate source store (PLT-21): candidate_source, candidate_query and an append-only status history.

A candidate keeps a snapshot of what the user saw, written by the raw-zone writer. It is not
evidence. Promotion writes a draft registry entry; the source is used only after that draft is
completed and merged as a normal registry entry.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import duckdb
import yaml

from pi_platform.connectors.base import FetchResult, RawPart, RemoteResource
from pi_platform.registry.schema import SourceSpec
from pi_platform.storage.raw import write_fetch

DDL = """
create schema if not exists candidates;
create sequence if not exists candidates.candidate_id_seq;
create table if not exists candidates.candidate_source (
    candidate_id    bigint primary key,
    url             varchar not null unique,
    publisher       varchar,
    title           varchar,
    licence         varchar,
    first_found_at  timestamptz not null,
    last_seen_at    timestamptz not null,
    request_count   integer not null default 1,
    snapshot_path   varchar not null,
    snapshot_sha256 varchar not null,
    status          varchar not null default 'candidate'
        check (status in ('candidate', 'in_review', 'verified', 'rejected')),
    status_reason   varchar,
    registry_id     varchar,
    reviewed_by     varchar,
    reviewed_at     timestamptz,
    check (status <> 'rejected' or status_reason is not null),
    check (status <> 'verified' or registry_id is not null)
);
create table if not exists candidates.candidate_query (
    candidate_id   bigint not null,
    query_text     varchar not null,
    resolved_place varchar,
    resolved_topic varchar,
    asked_at       timestamptz not null
);
create table if not exists candidates.candidate_status_history (
    candidate_id bigint not null,
    old_status   varchar,
    new_status   varchar not null,
    reason       varchar,
    changed_by   varchar not null,
    changed_at   timestamptz not null
);
-- A store made before titles were kept.
alter table candidates.candidate_source add column if not exists title varchar;
"""

# A rejected candidate can only come back through review, never straight to verified.
ALLOWED = {
    "in_review": {"candidate", "rejected"},
    "verified": {"in_review"},
    "rejected": {"candidate", "in_review"},
}


class CandidateError(ValueError):
    """The action breaks a rule of the candidate store."""


@dataclass(frozen=True)
class _SnapshotSource:
    """What the raw-zone writer needs to know. A candidate has no registry entry to pass."""

    id: str
    licence: str


def create_schema(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(DDL)


def normalise_url(url: str) -> str:
    """One key per page: lower-case scheme and host, no fragment. Only http and https."""
    parts = urlsplit(url.strip())
    if parts.scheme.lower() not in {"http", "https"} or not parts.hostname:
        raise CandidateError(f"not a web address: {url!r}")
    if parts.username or parts.password:
        raise CandidateError("a candidate URL must not contain a user name or password")
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path or "/", parts.query, ""))


def add_candidate(
    con: duckdb.DuckDBPyConnection,
    url: str,
    snapshot: bytes,
    query_text: str,
    *,
    ext: str = "html",
    http_status: int = 200,
    title: str | None = None,
    publisher: str | None = None,
    licence: str | None = None,
    resolved_place: str | None = None,
    resolved_topic: str | None = None,
    raw_root: str | None = None,
    now: datetime | None = None,
) -> int:
    """Stores a source found by a search. Finding it again raises its count and keeps its status."""
    url, now = normalise_url(url), now or datetime.now(UTC)
    row = con.execute("select candidate_id from candidates.candidate_source where url = ?", [url]).fetchone()
    if row:
        candidate_id = row[0]
        con.execute(
            """update candidates.candidate_source
               set request_count = request_count + 1, last_seen_at = ? where candidate_id = ?""",
            [now, candidate_id],
        )
    else:
        candidate_id = con.execute("select nextval('candidates.candidate_id_seq')").fetchone()[0]
        out = write_fetch(
            _SnapshotSource(f"candidate_{candidate_id}", licence or "unknown"),
            FetchResult(
                resource=RemoteResource(f"candidate_{candidate_id}", url, {"mode": "candidate_snapshot"}),
                parts=[RawPart(content=snapshot, ext=ext, url=url, http_status=http_status)],
                connector_version="candidate_snapshot/1",
            ),
            root=raw_root,
            now=now,
        )
        file = out.manifest["files"][0]
        con.execute(
            """insert into candidates.candidate_source
                   (candidate_id, url, title, publisher, licence, first_found_at, last_seen_at, snapshot_path,
                    snapshot_sha256)
               values (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            [candidate_id, url, title, publisher, licence, now, now, file["path"], file["sha256"]],
        )
        _log(con, candidate_id, None, "candidate", None, "search", now)
    con.execute(
        "insert into candidates.candidate_query values (?, ?, ?, ?, ?)",
        [candidate_id, query_text, resolved_place, resolved_topic, now],
    )
    return candidate_id


def get_candidate(con: duckdb.DuckDBPyConnection, candidate_id: int) -> dict[str, Any]:
    rows = _dicts(con.execute("select * from candidates.candidate_source where candidate_id = ?", [candidate_id]))
    if not rows:
        raise CandidateError(f"candidate {candidate_id} does not exist")
    return rows[0]


def list_candidates(con: duckdb.DuckDBPyConnection, status: str | None = None) -> list[dict[str, Any]]:
    """Most requested first: request_count is the review priority."""
    return _dicts(con.execute(
        """select * from candidates.candidate_source where ? is null or status = ?
           order by request_count desc, first_found_at, candidate_id""",
        [status, status],
    ))


def acceptance(con: duckdb.DuckDBPyConnection) -> tuple[int, int]:
    """How many candidates reviewers accepted, and how many they decided on."""
    return con.execute("""select count(*) filter (status = 'verified'), count(*) from candidates.candidate_source
                          where status in ('verified', 'rejected')""").fetchone()


def start_review(con: duckdb.DuckDBPyConnection, candidate_id: int, reviewer: str) -> None:
    _move(con, candidate_id, "in_review", reviewer)


def reject(con: duckdb.DuckDBPyConnection, candidate_id: int, reviewer: str, reason: str) -> None:
    if not (reason or "").strip():
        raise CandidateError("rejecting a candidate needs a reason")
    _move(con, candidate_id, "rejected", reviewer, reason=reason.strip())


def promote(
    con: duckdb.DuckDBPyConnection,
    candidate_id: int,
    reviewer: str,
    registry_id: str,
    drafts_dir: Path,
    *,
    publisher: str | None = None,
    licence: str | None = None,
) -> Path:
    """Marks a reviewed candidate as verified and writes a draft registry entry for a pull request."""
    c = get_candidate(con, candidate_id)
    _check_move(c, "verified")
    try:
        SourceSpec._snake(registry_id)
        licence = SourceSpec._licence_known(licence or c["licence"] or "")
    except ValueError as exc:
        raise CandidateError(str(exc)) from exc
    publisher = publisher or c["publisher"]
    if not publisher:
        raise CandidateError("promoting a candidate needs its publisher")
    path = drafts_dir / f"{registry_id}.yaml"
    if path.exists():
        raise CandidateError(f"{path} already exists")
    drafts_dir.mkdir(parents=True, exist_ok=True)
    path.write_text(_draft(c, registry_id, publisher, licence), encoding="utf-8")
    try:
        _move(con, candidate_id, "verified", reviewer, registry_id=registry_id, publisher=publisher, licence=licence)
    except Exception:
        path.unlink()
        raise
    return path


def _draft(c: dict[str, Any], registry_id: str, publisher: str, licence: str) -> str:
    known = {
        "id": registry_id,
        "title": c["title"] or "TODO",
        "publisher": publisher,
        "connector": "TODO",
        "endpoint": c["url"],
        "licence": licence,
        **{k: "TODO" for k in ("legal_basis", "cadence", "geography", "temporal_grain", "personal_data",
                               "sensitivity", "owner_domain", "evidence_kind")},
    }
    return (
        f"# Draft from candidate {c['candidate_id']}. Snapshot sha256: {c['snapshot_sha256']}.\n"
        "# Replace every TODO, move this file to pi_platform/registry/sources/, add the licence to\n"
        "# licences.yaml, run `pi registry-check`, then open a pull request.\n"
        + yaml.safe_dump(known, sort_keys=False, allow_unicode=True)
    )


def _check_move(c: dict[str, Any], new: str) -> None:
    if c["status"] not in ALLOWED[new]:
        allowed = " or ".join(f"'{s}'" for s in sorted(ALLOWED[new]))
        raise CandidateError(f"candidate {c['candidate_id']} is '{c['status']}'; only {allowed} can become '{new}'")


def _move(
    con: duckdb.DuckDBPyConnection, candidate_id: int, new: str, reviewer: str, *, reason: str | None = None,
    **fields: str,
) -> None:
    if not (reviewer or "").strip():
        raise CandidateError("a status change needs a reviewer")
    c, now = get_candidate(con, candidate_id), datetime.now(UTC)
    _check_move(c, new)
    values = {"status": new, "status_reason": reason, "reviewed_by": reviewer, "reviewed_at": now, **fields}
    con.execute("begin")
    try:
        con.execute(
            f"update candidates.candidate_source set {', '.join(f'{k} = ?' for k in values)} where candidate_id = ?",
            [*values.values(), candidate_id],
        )
        _log(con, candidate_id, c["status"], new, reason, reviewer, now)
        con.execute("commit")
    except Exception:
        con.execute("rollback")
        raise


def _log(con, candidate_id, old, new, reason, who, when) -> None:
    con.execute(
        "insert into candidates.candidate_status_history values (?, ?, ?, ?, ?, ?)",
        [candidate_id, old, new, reason, who, when],
    )


def _dicts(cur: duckdb.DuckDBPyConnection) -> list[dict[str, Any]]:
    names = [d[0] for d in cur.description]
    return [dict(zip(names, row, strict=True)) for row in cur.fetchall()]
