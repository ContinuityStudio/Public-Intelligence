"""Creates observation claims from public tables (INF-10).

A topic pack lists the statements it may publish under `claims_allowed` in question.yaml. This
module can only fill in those templates. It never creates an association or an explanation:
those need an analyst.

Running it again is safe. A claim that did not change is kept, and one whose value changed is
superseded, never edited.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import duckdb
import yaml
from pydantic import BaseModel, ConfigDict, Field

from pi_platform.claims.store import (
    ClaimError,
    Evidence,
    EvidenceKind,
    Level,
    NewClaim,
    add_claim,
    create_schema,
    get_claims,
    supersede_claim,
)
from pi_platform.config import domains_dir

PUBLIC_SCHEMA = "pub."


class Template(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    level: Level
    statement: str
    evidence_kind: EvidenceKind | None = None
    table: str | None = None
    where: str = "true"
    keys: list[str] = Field(default_factory=list)
    period: tuple[str, str] | None = None
    values: dict[str, str] = Field(default_factory=dict)
    counted: str | None = Field(None, description="SQL for the number of reports behind the figure.")


class ClaimRules(BaseModel):
    templates: list[Template]
    limitations: list[str] = Field(min_length=1)

    def template(self, statement: str) -> Template:
        """The allowed template with exactly this text. Anything else is rejected."""
        for t in self.templates:
            if t.statement == statement:
                return t
        raise ClaimError(f"statement is not in claims_allowed: {statement!r}")


def load_rules(domain: str, root: Path | None = None) -> ClaimRules:
    doc = yaml.safe_load(((root or domains_dir()) / domain / "question.yaml").read_text(encoding="utf-8"))
    return ClaimRules(templates=doc.get("claims_allowed") or [], limitations=doc["caveats_shown_with_every_view"])


def _candidates(con: duckdb.DuckDBPyConnection, t: Template) -> list[dict[str, Any]]:
    names = list(t.values)
    values = ", ".join(f"{t.values[n]} as v{i}" for i, n in enumerate(names))
    keys = ", ".join(f"{k} as k{i}" for i, k in enumerate(t.keys))
    rows = con.execute(
        f"""select {values}, {keys}, cast({t.period[0]} as varchar), cast({t.period[1]} as varchar),
                   _source_ids, _raw_paths, _transform_run_id
            from {t.table} where {t.where} order by {", ".join(t.keys)}"""
    ).fetchall()
    n, k = len(names), len(t.keys)
    return [
        {
            "values": dict(zip(names, r[:n], strict=True)),
            "keys": dict(zip(t.keys, r[n : n + k], strict=True)),
            "period": {"start": r[n + k], "end": r[n + k + 1]},
            "source_ids": r[n + k + 2],
            "raw_paths": r[n + k + 3],
            "run_id": r[n + k + 4],
        }
        for r in rows
    ]


def new_claim(domain: str, release_tag: str, rules: ClaimRules, statement: str, row: dict[str, Any]) -> NewClaim:
    t = rules.template(statement)
    if t.level != "observation":
        raise ClaimError(f"code only creates observations; '{t.id}' is an {t.level}")
    ward = row["keys"].get("ward_2026")
    return NewClaim(
        domain=domain,
        release_tag=release_tag,
        level="observation",
        statement=t.statement,
        values=row["values"],
        geography={"place_id": f"cct:ward:2026:{ward}"} if ward else None,
        period=row["period"],
        confidence="medium",
        limitations=rules.limitations,
        author_type="machine",
        evidence=[Evidence(
            evidence_kind=t.evidence_kind, source_ids=row["source_ids"], mart_table=t.table,
            mart_row_keys=row["keys"], raw_paths=row["raw_paths"], transform_run_id=row["run_id"],
        )],
    )


def change_reason(old: dict[str, Any], new: NewClaim) -> str:
    """Why code replaced a claim. The text says what changed, never why the City changed its records."""
    changed = [f"{k} from {old['values'].get(k)} to {v}" for k, v in new.values.items() if old["values"].get(k) != v]
    if changed:
        return f"Calculated again from newer records: {', '.join(changed)}."
    return "The limitations shown with it changed. The figure did not."


def build(
    con: duckdb.DuckDBPyConnection, domain: str, release_tag: str, registry_ids: list[str],
    rules: ClaimRules | None = None,
) -> dict[str, int]:
    """Creates every observation the public tables support. Returns how many were added, corrected and kept."""
    rules = rules or load_rules(domain)
    create_schema(con)

    def identity(statement: str, keys: dict | None, period: dict | None) -> str:
        return json.dumps([statement, keys, period], sort_keys=True)

    current = {
        identity(c["statement"], c["evidence"][0]["mart_row_keys"], c["period"]): c
        for c in get_claims(con, domain=domain)
        if c["author_type"] == "machine" and c["evidence"]
    }
    done = {"added": 0, "corrected": 0, "kept": 0}
    for t in rules.templates:
        if t.level != "observation" or not t.table:
            continue
        if not t.table.startswith(PUBLIC_SCHEMA):
            raise ClaimError(f"'{t.id}' reads {t.table}; claims may only read public tables")
        for row in _candidates(con, t):
            claim = new_claim(domain, release_tag, rules, t.statement, row)
            old = current.get(identity(t.statement, row["keys"], row["period"]))
            if old is None:
                add_claim(con, claim, registry_ids)
                done["added"] += 1
            elif old["values"] != claim.values or old["limitations"] != claim.limitations:
                supersede_claim(con, old["claim_id"], claim, registry_ids, change_reason(old, claim))
                done["corrected"] += 1
            else:
                done["kept"] += 1
    return done
