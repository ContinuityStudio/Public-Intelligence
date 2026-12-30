"""The coverage bar (03 §6.1) and coverage requests (03 §6.2) (PLT-22).

A topic is covered for a place only when every condition holds. Each failed condition is named, so
the result doubles as a list of what to build next.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

import duckdb
import fsspec

from pi_platform.claims.store import derive_epistemic, get_claims
from pi_platform.config import domains_dir, raw_url, taxonomy_path
from pi_platform.contracts.schema import ContractSpec, validate_contract_yaml
from pi_platform.gates.check import check_file
from pi_platform.gazetteer.store import PLACE_TABLE
from pi_platform.methods.check import check_pack
from pi_platform.taxonomy.schema import load_taxonomy

MIN_MONTHS = 12  # "with history" in 03 §6.1

NO_INDICATOR = "no published ward-level indicator"
NO_HISTORY = f"indicator has fewer than {MIN_MONTHS} settled months here"
NOT_IN_GRAPH = "indicator is not linked to this topic, place and a source in the graph"
NO_CLAIMS = "no claims yet"
BAD_STATUS = "a claim has no epistemic status, or the wrong one"
GATES = "the topic pack's gates have not all passed"
METHODS = "the methods page is missing or incomplete"

DDL = """
create schema if not exists coverage;
create table if not exists coverage.coverage_request (
    place_id   varchar,
    topic_id   varchar,
    query_text varchar not null,
    asked_at   timestamptz not null default now(),
    notify     boolean not null default false
);
create table if not exists coverage.imported_request (request_id varchar primary key);
"""

# Things people paste into a search box that identify a person.
EMAIL = re.compile(r"\S+@\S+")
LONG_NUMBER = re.compile(r"\+?\d(?:[\s().-]?\d){6,}")  # phone, ID, account and reference numbers
STREET_ADDRESS = re.compile(
    r"\b\d+[a-z]?\s+(?:[\w'-]+\s+){1,3}(?:street|st|road|rd|avenue|ave|drive|dr|lane|ln|close|crescent|cres|way|straat|weg)\b",
    re.IGNORECASE,
)
MAX_QUERY = 200
REQUEST_FOLDER = "coverage_requests"  # where the API queues requests, next to the raw zone


class CoverageError(ValueError):
    pass


@dataclass(frozen=True)
class CoverageResult:
    topic_id: str
    place_id: str
    missing: list[str] = field(default_factory=list)

    @property
    def covered(self) -> bool:
        return not self.missing


def _has_table(con: duckdb.DuckDBPyConnection, schema: str, name: str) -> bool:
    return bool(con.execute(
        "select count(*) from information_schema.tables where table_schema = ? and table_name = ?", [schema, name]
    ).fetchone()[0])


def _settled_months(con: duckdb.DuckDBPyConnection, spec: ContractSpec) -> dict[str, int]:
    """Settled months with a visible value, per area. The key '' counts them over all known areas."""
    schema, _, table = spec.table.rpartition(".")
    if not _has_table(con, schema or "main", table):
        return {}
    return {
        ward or "": n
        for ward, n in con.execute(
            f"""select ward_2026, count(distinct month) from {spec.table}
                where not is_provisional and not suppressed and ward_2026 <> 'unknown'
                group by grouping sets ((ward_2026), ())"""
        ).fetchall()
    }


def _graph_links(con: duckdb.DuckDBPyConnection) -> set[tuple[str, str, str]]:
    if not _has_table(con, "graph", "graph_edge"):
        return set()
    edges = con.execute("select src_id, edge_type, dst_id from graph.graph_edge where evidence is not null")
    return set(edges.fetchall())


def check_all(
    con: duckdb.DuckDBPyConnection, place_id: str | None = None, topic_id: str | None = None
) -> list[CoverageResult]:
    """One result per topic and place, in a stable order."""
    taxonomy = load_taxonomy(taxonomy_path())
    topics = sorted(taxonomy.by_id())
    places = {p: (kind, unit, set(parents or [])) for p, kind, unit, parents in con.execute(
        f"select place_id, place_type, unit_id, parent_ids from {PLACE_TABLE} order by place_id").fetchall()}
    if topic_id is not None and topic_id not in topics:
        raise CoverageError(f"unknown topic_id '{topic_id}'")
    if place_id is not None and place_id not in places:
        raise CoverageError(f"unknown place_id '{place_id}'")

    links = _graph_links(con)
    claims = get_claims(con) if _has_table(con, "claims", "claim") else []
    results = []
    for topic in topics if topic_id is None else [topic_id]:
        packs = []
        for ref in (i for i in taxonomy.topic_indicators if i.topic_id == topic):
            path = ref.contract_path(domains_dir())
            spec = validate_contract_yaml(path.name, path.read_text(encoding="utf-8"))
            if spec.status == "published":
                folder = path.parent.parent
                packs.append({
                    "spec": spec,
                    "node": f"Indicator:{ref.indicator_contract}.v{ref.version}",
                    "months": _settled_months(con, spec),
                    "claims": [c for c in claims if c["domain"] == folder.name],
                    "gates": check_file(folder / "question.yaml").all_pass,
                    "methods": (folder / "methods.md").is_file() and not check_pack(folder),
                })
        for place in places if place_id is None else [place_id]:
            kind, unit, parents = places[place]
            tries = [_missing(p, f"Topic:{topic}", place, kind, unit, parents, links) for p in packs]
            # The indicator that is closest to the bar decides, so the list is what is left to do.
            results.append(CoverageResult(topic, place, min(tries, key=len, default=[NO_INDICATOR])))
    return results


def _missing(pack: dict[str, Any], topic: str, place: str, kind: str, unit: str, parents: set[str], links) -> list[str]:
    missing = []
    # A suburb has no figures of its own: every ward it lies in must qualify.
    wards = sorted(p.rsplit(":", 1)[1] for p in parents if p.startswith("cct:ward:"))
    units = {"ward": [unit], "suburb": wards}.get(kind, [""])
    if not units or min(pack["months"].get(u, 0) for u in units) < MIN_MONTHS:
        missing.append(NO_HISTORY)
    sources = {dst for src, edge, dst in links if src == pack["node"] and edge == "DERIVED_FROM"}
    near = {f"Place:{p}" for p in parents | {place}}
    about_place = any((s, "REPORTS_ON", p) in links for s in sources for p in near)
    if (pack["node"], "MEASURES", topic) not in links or not about_place:
        missing.append(NOT_IN_GRAPH)
    # A city has no claims of its own yet: the claims about its wards count.
    here = [
        c for c in pack["claims"]
        if (at := (c["geography"] or {}).get("place_id")) == place
        or (kind == "municipality" and at)
        or (kind == "suburb" and at in parents)
    ]
    if not here:
        missing.append(NO_CLAIMS)
    if any(c["epistemic"] != derive_epistemic(e["evidence_kind"] for e in c["evidence"]) for c in here):
        missing.append(BAD_STATUS)
    if not pack["gates"]:
        missing.append(GATES)
    if not pack["methods"]:
        missing.append(METHODS)
    return missing


def clean_query(text: str) -> str:
    """The query without e-mail addresses, long numbers and street addresses, cut to MAX_QUERY characters."""
    for pattern, label in ((EMAIL, "[email]"), (LONG_NUMBER, "[number]"), (STREET_ADDRESS, "[address]")):
        text = pattern.sub(label, text)
    return " ".join(text.split())[:MAX_QUERY]


def check_request(
    con: duckdb.DuckDBPyConnection, query_text: str, place_id: str | None, topic_id: str | None
) -> str:
    """The cleaned query text, or an error when it is empty or names an unknown place or topic."""
    text = clean_query(query_text)
    if not text:
        raise CoverageError("query_text is empty")
    if topic_id is not None and topic_id not in load_taxonomy(taxonomy_path()).by_id():
        raise CoverageError(f"unknown topic_id '{topic_id}'")
    if place_id is not None and not con.execute(
        f"select count(*) from {PLACE_TABLE} where place_id = ?", [place_id]
    ).fetchone()[0]:
        raise CoverageError(f"unknown place_id '{place_id}'")
    return text


def log_request(
    con: duckdb.DuckDBPyConnection,
    query_text: str,
    place_id: str | None = None,
    topic_id: str | None = None,
    notify: bool = False,
    asked_at: str | None = None,
) -> None:
    """Records that someone asked for something we do not cover. Never stores who asked.

    There is no field for contact details: `notify` only says that someone wants to hear back, and
    their details belong in a separate store. Names cannot be detected, so `query_text` is for
    maintainers only. Publish `request_counts`, never the text.
    """
    text = check_request(con, query_text, place_id, topic_id)
    con.execute(DDL)
    con.execute(
        """insert into coverage.coverage_request (place_id, topic_id, query_text, notify, asked_at)
           values (?, ?, ?, ?, coalesce(cast(? as timestamptz), now()))""",
        [place_id, topic_id, text, notify, asked_at],
    )


def import_requests(con: duckdb.DuckDBPyConnection, root: str | None = None) -> tuple[int, list[str]]:
    """Counts the requests that the API queued as files. Each file counts once, and none is changed.

    Returns how many were added and which files could not be read. One bad file never stops the rest.
    """
    con.execute(DDL)
    fs, folder = fsspec.core.url_to_fs(f"{(root or raw_url()).rstrip('/')}/{REQUEST_FOLDER}")
    done = {r[0] for r in con.execute("select request_id from coverage.imported_request").fetchall()}
    added, bad = 0, []
    for path in sorted(fs.glob(f"{folder}/*.json")):
        name = path.rsplit("/", 1)[-1].removesuffix(".json")
        if name in done:
            continue
        con.execute("begin")
        try:
            with fs.open(path, encoding="utf-8", mode="r") as fh:
                r = json.load(fh)
            log_request(con, r["query_text"], r["place_id"], r["topic_id"], asked_at=r["asked_at"])
            con.execute("insert into coverage.imported_request values (?)", [name])
            con.execute("commit")
            added += 1
        except (ValueError, KeyError, TypeError, duckdb.Error) as exc:
            con.execute("rollback")
            bad.append(f"{name}: {exc}")
    return added, bad


def request_counts(con: duckdb.DuckDBPyConnection) -> list[dict[str, Any]]:
    """Requests per place and topic, most asked first. Safe to publish."""
    if not _has_table(con, "coverage", "coverage_request"):
        return []
    rows = con.execute(
        """select place_id, topic_id, count(*), count(*) filter (notify) from coverage.coverage_request
           group by all order by 3 desc, 1 nulls last, 2 nulls last"""
    ).fetchall()
    return [dict(zip(("place_id", "topic_id", "requests", "notify"), r, strict=True)) for r in rows]
