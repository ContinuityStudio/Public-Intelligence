"""Reads findings from the warehouse, and only from the public schema and the claims store.

Nothing is served before its gates pass: a draft contract and the claims of a topic pack that has
not passed every gate are hidden. `preview` shows them, for local work and tests.
"""

from __future__ import annotations

import json
import re
import uuid
from datetime import UTC, date, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

import duckdb
import fsspec
import yaml

from pi_platform.claims.store import get_claims
from pi_platform.config import domains_dir, raw_url
from pi_platform.contracts.schema import ContractSpec, load_contracts
from pi_platform.coverage.store import EMAIL, LONG_NUMBER, REQUEST_FOLDER, check_request, clean_query
from pi_platform.gates.check import check_file
from pi_platform.gazetteer.store import PLACE_TABLE
from pi_platform.registry.loader import load_registry
from serving.api import models as m

FETCH_TS = re.compile(r"/(\d{8}T\d{6}Z)/")
SOURCE_FILE = re.compile(r"(\w+)/\d{8}T\d{6}Z/")
RAW_PATHS = (("claims.claim_evidence", "raw_paths"), ("harm.harm_geo_boundary", "_raw_paths"))
# How to find the rows of one ward, per boundary set. A small area can lie in more than one ward.
WARD_ROWS = {"cct_ward": "ward_2026 = ?", "h3_res8": "list_contains(string_split(wards_2026, ','), ?)"}
CONFIDENCE = ["low", "medium", "high"]
PUBLIC_SCHEMA = "pub."


class NotFound(LookupError):
    pass


@lru_cache(maxsize=16)
def _parsed(path: str, changed: int) -> dict[str, Any]:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}


def question(pack: str = "infrastructure") -> dict[str, Any]:
    """The question file of a topic pack. Read again only when it changes. Do not modify the result."""
    path = domains_dir() / pack / "question.yaml"
    return _parsed(str(path), path.stat().st_mtime_ns)


class Rules:
    """What may be served, from the registry, the contracts and the gates. The server reads it once."""

    def __init__(self, preview: bool = False):
        self.preview = preview
        self.registry = load_registry()
        self.contracts: dict[str, tuple[str, ContractSpec]] = {}
        for key, spec in load_contracts(domains_dir()).items():
            if spec.status != "draft" or preview:
                self.contracts[f"{spec.name}.v{spec.version}"] = (key.split("/", 1)[0], spec)
        self.packs = {p.parent.name: question(p.parent.name) for p in sorted(domains_dir().glob("*/question.yaml"))
                      if preview or check_file(p).all_pass}


class Store:
    def __init__(self, con: duckdb.DuckDBPyConnection, preview: bool = False, rules: Rules | None = None):
        rules = rules or Rules(preview)
        self.con, self.preview = con, rules.preview
        self.registry, self.contracts, self.packs = rules.registry, rules.contracts, rules.packs

    # --- shared parts -----------------------------------------------------------------------------

    def sources(self, ids: set[str]) -> list[m.SourceRef]:
        return [
            m.SourceRef(source_id=i, title=s.title, publisher=s.publisher, url=s.endpoint, licence=s.licence,
                        evidence_kind=s.evidence_kind)
            for i in sorted(ids) if (s := self.registry[i])
        ]

    @staticmethod
    def _fetched(raw_paths: list[str]) -> datetime | None:
        stamps = [t.group(1) for p in raw_paths if (t := FETCH_TS.search(p))]
        return datetime.strptime(max(stamps), "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC) if stamps else None

    def fetched_by_source(self) -> dict[str, datetime]:
        """When the newest file of each source was fetched. A source whose files are not known is left out."""
        have = {r[0] for r in self.con.execute(
            "select table_schema || '.' || table_name from information_schema.tables").fetchall()}
        newest: dict[str, datetime] = {}
        for table, column in RAW_PATHS:
            if table not in have:
                continue
            for (path,) in self.con.execute(f"select distinct unnest({column}) from {table}").fetchall():
                found = SOURCE_FILE.search(path)
                if found and (stamp := self._fetched([path])):
                    newest[found[1]] = max(stamp, newest.get(found[1], stamp))
        return newest

    def unit(self, place_id: str) -> tuple[str, str]:
        row = self.con.execute(
            f"select place_type, unit_id from {PLACE_TABLE} where place_id = ?", [place_id]
        ).fetchone()
        if row is None:
            raise NotFound(f"unknown place_id '{place_id}'")
        return row

    def place(self, place_id: str) -> tuple[str, str]:
        """(place type, name) of a known place."""
        row = self.con.execute(
            f"select place_type, canonical_name from {PLACE_TABLE} where place_id = ?", [place_id]
        ).fetchone()
        if row is None:
            raise NotFound(f"unknown place_id '{place_id}'")
        return row

    # --- indicators -------------------------------------------------------------------------------

    def list_indicators(self) -> list[m.IndicatorSummary]:
        return [m.IndicatorSummary(contract=k, status=s.status, nature=s.nature, definition=s.definition.strip())
                for k, (_, s) in sorted(self.contracts.items())]

    def indicator(
        self, contract: str, place_id: str | None = None, start: date | None = None, end: date | None = None,
        limit: int | None = 1000, offset: int = 0,
    ) -> m.IndicatorResponse:
        if contract not in self.contracts:
            raise NotFound(f"unknown indicator '{contract}'")
        pack, spec = self.contracts[contract]
        if not spec.table.startswith(PUBLIC_SCHEMA):
            raise NotFound(f"indicator '{contract}' has no public table")
        where, params = ["true"], []
        if place_id is not None:
            kind, unit = self.unit(place_id)
            if kind == "ward":
                if spec.boundary_set not in WARD_ROWS:
                    raise NotFound(f"indicator '{contract}' is for the whole city only")
                where.append(WARD_ROWS[spec.boundary_set])
                params.append(unit)
        first_col, last_col = spec.period_columns or ("month", "month")
        for test, bound in ((f"{last_col} >= ?", start), (f"{first_col} <= ?", end)):
            if bound is not None:
                where.append(test)
                params.append(bound)
        clause = " and ".join(where)
        first, last, total, source_ids, raw_paths, confidence = self.con.execute(
            f"""select min({first_col}), max({last_col}), count(*), flatten(list(_source_ids)),
                       flatten(list(_raw_paths)), list(distinct {spec.confidence_field})
                from {spec.table} where {clause}""", params,
        ).fetchone()
        if not total:
            raise NotFound("no rows match. For a public count, no row means that nobody made a report")
        columns = [c.name for c in spec.columns]
        cur = self.con.execute(
            f"select {', '.join(columns)} from {spec.table} where {clause} order by all limit ? offset ?",
            [*params, limit, offset],
        )
        return m.IndicatorResponse(
            contract=contract, status=spec.status, nature=spec.nature, licence=spec.licence,
            columns={c.name: c.description for c in spec.columns},
            total=total, rows=[dict(zip(columns, r, strict=True)) for r in cur.fetchall()],
            sources=self.sources(set(source_ids)),
            dates=m.Dates(start=first, end=last, fetched=self._fetched(raw_paths)),
            coverage=m.Coverage(place_id=place_id, boundary_vintage=spec.boundary_vintage,
                                note="Months are given by their first day. No row means no reports."),
            definitions=[spec.definition.strip()],
            limitations=question(pack)["caveats_shown_with_every_view"],
            confidence=min(confidence, key=CONFIDENCE.index),
        )

    # --- claims -----------------------------------------------------------------------------------

    def _has_claims(self) -> bool:
        return bool(self.con.execute(
            "select count(*) from information_schema.tables where table_schema = 'claims' and table_name = 'claim'"
        ).fetchone()[0])

    def every_claim(self) -> list[dict[str, Any]]:
        """Stored claims, corrected ones included. The caller must check `packs` before showing one."""
        return get_claims(self.con, include_superseded=True) if self._has_claims() else []

    def claims(
        self, place_id: str | None = None, domain: str | None = None, claim_ids: list[int] | None = None,
        limit: int = 100, offset: int = 0,
    ) -> m.ClaimsResponse:
        if place_id is not None:
            self.unit(place_id)
        found = [
            c for c in (get_claims(self.con, claim_ids=claim_ids, domain=domain) if self._has_claims() else [])
            if c["domain"] in self.packs
            and (place_id is None or (c["geography"] or {}).get("place_id") == place_id)
        ]
        return m.ClaimsResponse(total=len(found), claims=[self._claim(c) for c in found[offset : offset + limit]])

    def claim(self, claim_id: int) -> m.ClaimOut:
        """One current claim. A draft one does not exist for the reader."""
        found = self.claims(claim_ids=[claim_id]).claims
        if not found:
            raise NotFound(f"no current claim {claim_id}")
        return found[0]

    def _claim(self, c: dict[str, Any]) -> m.ClaimOut:
        pack = self.packs[c["domain"]]
        contracts = {s.table: s for p, s in self.contracts.values() if p == c["domain"]}
        definitions = [contracts[t].definition.strip() for t in
                       sorted({e["mart_table"] for e in c["evidence"]} & set(contracts))]
        return m.ClaimOut(
            claim_id=c["claim_id"], level=c["level"], epistemic=c["epistemic"], text=c["text"], values=c["values"],
            author_type=c["author_type"], release=c["release_tag"], supersedes=c["supersedes"],
            evidence=[m.EvidenceRef(evidence_kind=e["evidence_kind"], table=e["mart_table"],
                                    row_keys=e["mart_row_keys"], source_ids=e["source_ids"],
                                    transform_run_id=e["transform_run_id"]) for e in c["evidence"]],
            sources=self.sources({s for e in c["evidence"] for s in e["source_ids"]}),
            dates=m.Dates(**c["period"], fetched=self._fetched([p for e in c["evidence"] for p in e["raw_paths"]])),
            coverage=m.Coverage(place_id=(c["geography"] or {}).get("place_id"), boundary_vintage="2026",
                                note=f"One area and one period. Part of: {pack['question'].strip()}"),
            definitions=definitions or [x["definition"].strip() for x in pack["measures"]],
            limitations=c["limitations"], confidence=c["confidence"],
        )


def _queue(folder: str, record: dict[str, Any], root: str | None) -> None:
    path = f"{(root or raw_url()).rstrip('/')}/{folder}/{record['id']}.json"
    with fsspec.open(path, "w", encoding="utf-8", auto_mkdir=True) as fh:
        json.dump(record, fh, ensure_ascii=False, indent=2)


def _new_id() -> str:
    return f"{datetime.now(UTC):%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:8]}"


def queue_correction(body: m.CorrectionIn, root: str | None = None) -> m.CorrectionOut:
    """Writes one JSON file to the review queue. Nothing else changes until a person acts on it."""
    cid = _new_id()
    message = LONG_NUMBER.sub("[number]", EMAIL.sub("[email]", body.message))
    _queue("corrections", {"id": cid, "status": "queued", "about": body.about, "ref": body.ref, "message": message},
           root)
    return m.CorrectionOut(correction_id=cid, note="A person will review this. Nothing changes until then.")


def queue_coverage_request(
    con: duckdb.DuckDBPyConnection, body: m.CoverageRequestIn, root: str | None = None
) -> m.CoverageRequestOut:
    """Writes one JSON file. `pi coverage-requests` counts it at the next build: this API never writes to the
    warehouse."""
    check_request(con, body.query, body.place_id, body.topic_id)
    rid = _new_id()
    _queue(REQUEST_FOLDER, {"id": rid, "query_text": clean_query(body.query), "place_id": body.place_id,
                            "topic_id": body.topic_id, "asked_at": datetime.now(UTC).isoformat()}, root)
    return m.CoverageRequestOut(request_id=rid, note="Thank you. The most requested gaps are filled first.")


def open_warehouse(path: str | Path) -> duckdb.DuckDBPyConnection:
    if not Path(path).is_file():
        raise FileNotFoundError(f"warehouse {path} not found; run the pipeline and dbt first")
    return duckdb.connect(str(path), read_only=True)
