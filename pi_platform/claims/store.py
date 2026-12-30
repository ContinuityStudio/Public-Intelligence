"""Claims store v1 (PLT-05): claim, its evidence, dependencies and reason for change in DuckDB (03 §1).

The store is append-only. There is no update or delete: a correction is a new claim that
supersedes the old one, and the old one stays readable. Every rule is checked before anything is
written, and `check_store` checks the same rules again on what is stored.
"""

from __future__ import annotations

import json
import string
from collections.abc import Iterable
from typing import Any, Literal

import duckdb
from pydantic import BaseModel, ConfigDict, Field, model_validator

Level = Literal["observation", "association", "explanation"]
EvidenceKind = Literal["verified_record", "reported", "estimate", "inference"]
Epistemic = Literal["known", "estimated", "reported"]
AuthorType = Literal["analyst", "machine", "machine_reviewed"]

DDL = """
create schema if not exists claims;
create sequence if not exists claims.claim_id_seq;
create table if not exists claims.claim (
    claim_id     bigint primary key,
    domain       varchar not null,
    release_tag  varchar not null,
    level        varchar not null check (level in ('observation', 'association', 'explanation')),
    statement    varchar not null,
    "values"     json not null,
    geography    json,
    period       json,
    confidence   varchar not null check (confidence in ('high', 'medium', 'low')),
    epistemic    varchar not null check (epistemic in ('known', 'estimated', 'reported')),
    limitations  varchar[] not null,
    author_type  varchar not null check (author_type in ('analyst', 'machine', 'machine_reviewed')),
    reviewed_by  varchar,
    supersedes   bigint unique references claims.claim (claim_id),
    created_at   timestamptz not null default now()
);
create table if not exists claims.claim_evidence (
    claim_id         bigint not null references claims.claim (claim_id),
    evidence_kind    varchar not null
        check (evidence_kind in ('verified_record', 'reported', 'estimate', 'inference')),
    mart_table       varchar,
    mart_row_keys    json,
    source_ids       varchar[] not null,
    raw_paths        varchar[],
    transform_run_id varchar
);
create table if not exists claims.claim_dependency (
    claim_id   bigint not null references claims.claim (claim_id),
    depends_on bigint not null references claims.claim (claim_id),
    primary key (claim_id, depends_on)
);
create table if not exists claims.claim_change (
    claim_id  bigint primary key references claims.claim (claim_id),
    reason    varchar not null check (length(trim(reason)) > 0)
);
"""


class ClaimError(ValueError):
    """The claim breaks a rule of 03 §1 and was not stored."""


def derive_epistemic(kinds: Iterable[str]) -> Epistemic:
    """The weakest evidence decides (03 §6)."""
    found = set(kinds)
    if not found:
        raise ClaimError("a claim needs at least one evidence row")
    if found & {"estimate", "inference"}:
        return "estimated"
    if "reported" in found:
        return "reported"
    return "known"


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_kind: EvidenceKind
    source_ids: list[str] = Field(min_length=1)
    mart_table: str | None = None
    mart_row_keys: dict[str, Any] | None = None
    raw_paths: list[str] = Field(default_factory=list)
    transform_run_id: str | None = None


class NewClaim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    domain: str = Field(min_length=1)
    release_tag: str = Field(min_length=1)
    level: Level
    statement: str = Field(min_length=1, description="Template with {placeholders}; numbers go in `values`.")
    values: dict[str, Any] = Field(default_factory=dict)
    geography: dict[str, Any] | None = None
    period: dict[str, Any] | None = None
    confidence: Literal["high", "medium", "low"]
    epistemic: Epistemic | None = Field(None, description="Derived from evidence. If given, it must match.")
    limitations: list[str] = Field(min_length=1)
    author_type: AuthorType
    reviewed_by: str | None = None
    evidence: list[Evidence]
    depends_on: list[int] = Field(default_factory=list)

    @model_validator(mode="after")
    def _placeholders_have_values(self) -> NewClaim:
        try:
            names = {name for _, name, _, _ in string.Formatter().parse(self.statement) if name is not None}
        except ValueError as exc:
            raise ValueError(f"statement is not a valid template: {exc}") from exc
        if names != set(self.values):
            raise ValueError(
                f"statement placeholders {sorted(names)} and values {sorted(self.values)} must be the same"
            )
        return self


def create_schema(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(DDL)


def render(statement: str, values: dict[str, Any]) -> str:
    return statement.format(**values)


def _rule_errors(
    level: str,
    author_type: str,
    reviewed_by: str | None,
    epistemic: str | None,
    evidence_kinds: list[str],
    dependency_levels: list[str],
) -> list[str]:
    """The rules of 03 §1 and §6 that depend on evidence, dependencies and authorship."""
    errors = []
    if not evidence_kinds:
        errors.append("a claim needs at least one evidence row")
    else:
        derived = derive_epistemic(evidence_kinds)
        if epistemic is not None and epistemic != derived:
            errors.append(f"epistemic is '{epistemic}' but its evidence makes it '{derived}'")
    if level == "association" and dependency_levels.count("observation") < 2:
        errors.append("an association needs at least 2 observations")
    if level == "explanation" and author_type == "machine":
        errors.append("an explanation cannot be machine-authored; an analyst must write or review it")
    if author_type == "machine_reviewed" and not (reviewed_by or "").strip():
        errors.append("a machine_reviewed claim needs `reviewed_by`")
    return errors


def add_claim(
    con: duckdb.DuckDBPyConnection,
    claim: NewClaim,
    registry_ids: Iterable[str],
    supersedes: int | None = None,
    reason: str | None = None,
) -> int:
    """Stores one claim with its evidence and dependencies, and returns its id.

    A claim that replaces another needs a `reason`, which is published in the corrections log.

    `registry_ids` are the source ids that may support a claim. A candidate source is never in the
    registry, so unverified material cannot become evidence (03 §7).
    """
    if (supersedes is None) != (not (reason or "").strip()):
        raise ClaimError("a correction needs a reason, and only a correction has one")
    known = set(registry_ids)
    unknown = sorted({s for e in claim.evidence for s in e.source_ids} - known)
    if unknown:
        raise ClaimError(f"evidence cites sources that are not in the registry: {', '.join(unknown)}")
    depends_on = sorted(set(claim.depends_on))
    levels = dict(
        con.execute(
            "select claim_id, level from claims.claim where list_contains(?::bigint[], claim_id)", [depends_on]
        ).fetchall()
    )
    missing = [d for d in depends_on if d not in levels]
    if missing:
        raise ClaimError(f"depends on claims that do not exist: {missing}")
    kinds = [e.evidence_kind for e in claim.evidence]
    errors = _rule_errors(
        claim.level, claim.author_type, claim.reviewed_by, claim.epistemic, kinds, list(levels.values())
    )
    if errors:
        raise ClaimError("; ".join(errors))

    con.execute("begin")
    try:
        claim_id = con.execute("select nextval('claims.claim_id_seq')").fetchone()[0]
        con.execute(
            """insert into claims.claim (claim_id, domain, release_tag, level, statement, "values", geography, period,
                   confidence, epistemic, limitations, author_type, reviewed_by, supersedes)
               values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            [
                claim_id, claim.domain, claim.release_tag, claim.level, claim.statement, _json(claim.values),
                _json(claim.geography), _json(claim.period), claim.confidence, derive_epistemic(kinds),
                claim.limitations, claim.author_type, claim.reviewed_by, supersedes,
            ],
        )
        for e in claim.evidence:
            con.execute(
                "insert into claims.claim_evidence values (?, ?, ?, ?, ?, ?, ?)",
                [claim_id, e.evidence_kind, e.mart_table, _json(e.mart_row_keys), e.source_ids, e.raw_paths,
                 e.transform_run_id],
            )
        for d in depends_on:
            con.execute("insert into claims.claim_dependency values (?, ?)", [claim_id, d])
        if reason:
            con.execute("insert into claims.claim_change values (?, ?)", [claim_id, reason.strip()])
        con.execute("commit")
    except Exception:
        con.execute("rollback")
        raise
    return claim_id


def supersede_claim(
    con: duckdb.DuckDBPyConnection, old_claim_id: int, claim: NewClaim, registry_ids: Iterable[str], reason: str,
) -> int:
    """Corrects a claim by adding a new one. The old claim is not changed. Readers see the reason."""
    row = con.execute(
        """select c.claim_id, n.claim_id from claims.claim c
           left join claims.claim n on n.supersedes = c.claim_id where c.claim_id = ?""",
        [old_claim_id],
    ).fetchone()
    if row is None:
        raise ClaimError(f"claim {old_claim_id} does not exist")
    if row[1] is not None:
        raise ClaimError(f"claim {old_claim_id} is already superseded by claim {row[1]}; correct that one")
    return add_claim(con, claim, registry_ids, supersedes=old_claim_id, reason=reason)


def get_claims(
    con: duckdb.DuckDBPyConnection,
    claim_ids: list[int] | None = None,
    domain: str | None = None,
    include_superseded: bool = False,
) -> list[dict[str, Any]]:
    """Claims with evidence and dependencies, oldest first.

    `superseded_by` flags corrected ones, and `change_reason` says why a claim replaced another.
    """
    where, params = ["true"], []
    if claim_ids is not None:
        where.append("list_contains(?::bigint[], c.claim_id)")
        params.append(claim_ids)
    if domain is not None:
        where.append("c.domain = ?")
        params.append(domain)
    if not include_superseded:
        where.append("n.claim_id is null")
    cur = con.execute(
        f"""select c.*, n.claim_id as superseded_by, h.reason as change_reason from claims.claim c
            left join claims.claim n on n.supersedes = c.claim_id
            left join claims.claim_change h on h.claim_id = c.claim_id
            where {" and ".join(where)} order by c.claim_id""",
        params,
    )
    out = _dicts(cur)
    by_id = {c["claim_id"]: c for c in out}
    for c in out:
        for key in ("values", "geography", "period"):
            c[key] = json.loads(c[key]) if c[key] is not None else None
        c["text"] = render(c["statement"], c["values"])
        c["evidence"], c["depends_on"] = [], []
    ids = list(by_id)
    evidence = con.execute(
        "select * from claims.claim_evidence where list_contains(?::bigint[], claim_id) order by rowid", [ids]
    )
    for e in _dicts(evidence):
        e["mart_row_keys"] = json.loads(e["mart_row_keys"]) if e["mart_row_keys"] is not None else None
        by_id[e.pop("claim_id")]["evidence"].append(e)
    for cid, dep in con.execute(
        "select * from claims.claim_dependency where list_contains(?::bigint[], claim_id) order by 1, 2", [ids]
    ).fetchall():
        by_id[cid]["depends_on"].append(dep)
    return out


def check_store(con: duckdb.DuckDBPyConnection, registry_ids: Iterable[str]) -> list[str]:
    """Checks every stored claim against the rules again, for example before a release."""
    known = set(registry_ids)
    claims = get_claims(con, include_superseded=True)
    levels = {c["claim_id"]: c["level"] for c in claims}
    errors = []
    for c in claims:
        problems = _rule_errors(
            c["level"], c["author_type"], c["reviewed_by"], c["epistemic"],
            [e["evidence_kind"] for e in c["evidence"]], [levels[d] for d in c["depends_on"]],
        )
        unknown = sorted({s for e in c["evidence"] for s in e["source_ids"]} - known)
        if unknown:
            problems.append(f"evidence cites sources that are not in the registry: {', '.join(unknown)}")
        errors += [f"claim {c['claim_id']}: {p}" for p in problems]
    return errors


def _json(value: Any) -> str | None:
    return None if value is None else json.dumps(value, default=str, ensure_ascii=False)


def _dicts(cur: duckdb.DuckDBPyConnection) -> list[dict[str, Any]]:
    names = [d[0] for d in cur.description]
    return [dict(zip(names, row, strict=True)) for row in cur.fetchall()]
