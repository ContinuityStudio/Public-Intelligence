"""Command line entry point. Run `pi --help` for the list of commands."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pi_platform import doctor, web_check
from pi_platform.candidates import cli as candidates_cli
from pi_platform.claims import observations
from pi_platform.config import warehouse_path
from pi_platform.contracts import check as contracts
from pi_platform.coverage import store as coverage
from pi_platform.events import store as events
from pi_platform.gates import check as gates
from pi_platform.gazetteer import store as gazetteer
from pi_platform.graph import build as graph
from pi_platform.methods import check as methods
from pi_platform.pipeline import fetch_source, stage_latest
from pi_platform.registry.loader import load_registry
from pi_platform.routing import travel_time
from pi_platform.taxonomy import check as taxonomy
from pi_platform.validation.fields import SchemaChanged


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="pi")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor", help="check your setup: Python, dependencies, dbt, DuckDB extensions, fixtures")
    sub.add_parser("registry-check", help="validate every source registry entry")
    for name in ("fetch", "run"):
        s = sub.add_parser(name, help=f"{name} one source" + (" then stage it" if name == "run" else ""))
        s.add_argument("source_id")
        s.add_argument("--where", help="bounded fetch (backfill window); does not move the watermark")
    s = sub.add_parser("stage", help="stage the latest raw fetch of a source")
    s.add_argument("source_id")
    g = sub.add_parser("gates-check", help="report feasibility gates for every product")
    g.add_argument("--require-pass", action="store_true")
    c = sub.add_parser("contract-check", help="validate every indicator contract and warehouse columns")
    c.add_argument("--warehouse", help="path to DuckDB warehouse file")
    c.add_argument("--require-warehouse", action="store_true", help="fail if contracts exist and warehouse is missing")
    c.add_argument("--base-ref", help="git ref to compare published contract versions against")
    sub.add_parser("methods-check", help="check that methods.md explains the bias of every source")
    sub.add_parser("taxonomy-check", help="validate the topic taxonomy and its indicator links")
    gz = sub.add_parser("gazetteer", help="build the alias table or look up a place name")
    gz_sub = gz.add_subparsers(dest="gz_cmd", required=True)
    gz_build = gz_sub.add_parser("build", help="validate places and aliases, then write gazetteer.gazetteer_alias")
    gz_build.add_argument("--warehouse", help="path to DuckDB warehouse file")
    gz_look = gz_sub.add_parser("lookup", help="resolve typed text to place_ids; no match is never a guess")
    gz_look.add_argument("text")
    gz_look.add_argument("--warehouse", help="path to DuckDB warehouse file")
    gr = sub.add_parser("graph", help="build the knowledge graph from the registry, gazetteer, taxonomy and claims")
    gr.add_argument("graph_cmd", choices=["build"])
    gr.add_argument("--warehouse", help="path to DuckDB warehouse file")
    cl = sub.add_parser("claims", help="create observation claims from the public tables")
    cl.add_argument("claims_cmd", choices=["build"])
    cl.add_argument("domain", help="topic pack, for example infrastructure")
    cl.add_argument("--release", required=True, help="release tag stored on every new claim")
    cl.add_argument("--warehouse", help="path to DuckDB warehouse file")
    cov = sub.add_parser("coverage", help="which topic and place pairs meet the coverage bar, and what is missing")
    cov.add_argument("--place", help="only this place_id")
    cov.add_argument("--topic", help="only this topic_id")
    cov.add_argument("--warehouse", help="path to DuckDB warehouse file")
    wd = sub.add_parser("web-data", help="write the data that the website is built from")
    wd.add_argument("--warehouse", help="path to DuckDB warehouse file")
    wd.add_argument("--out", default="apps/web/data", help="folder to write to")
    wd.add_argument("--preview", action="store_true", help="also export drafts; such a build cannot be published")
    wc = sub.add_parser("web-check", help="fail if a website build contains sample data or drafts")
    wc.add_argument("build", help="folder with the built site")
    evc = sub.add_parser("events-check", help="validate the dated events of every topic pack")
    evc.add_argument("--warehouse", help="also compare every place with the gazetteer in this DuckDB file")
    cr = sub.add_parser("coverage-requests", help="count the requests that the API queued, then list them")
    cr.add_argument("--warehouse", help="path to DuckDB warehouse file")
    ev = sub.add_parser("eval", help="score query interpretation or source discovery against its gold set")
    ev.add_argument("suite", choices=["search", "discovery"])
    ev.add_argument("--mode", choices=["rules", "recorded", "live"], default="recorded",
                    help="live calls the Claude API and costs money")
    ev.add_argument("--record", action="store_true", help="with --mode live, save the responses for CI")
    ev.add_argument("--limit", type=int, help="score only the first N queries")
    ev.add_argument("--misses", action="store_true", help="list every query that was not fully right")
    ev.add_argument("--warehouse", help="path to DuckDB warehouse file")
    candidates_cli.add_parser(sub)
    travel_time.add_parser(sub)
    args = p.parse_args(argv)

    if args.cmd == "doctor":
        return doctor.run()
    if args.cmd == "registry-check":
        reg = load_registry()
        for sid, spec in reg.items():
            print(f"ok  {sid:28} {spec.connector:12} {spec.cadence}")
        return 0
    if args.cmd == "gates-check":
        return gates.run(require_pass=args.require_pass)
    if args.cmd == "contract-check":
        return contracts.run(
            warehouse=args.warehouse,
            require_warehouse=args.require_warehouse,
            base_ref=args.base_ref,
        )
    if args.cmd == "methods-check":
        return methods.run()
    if args.cmd == "taxonomy-check":
        return taxonomy.run()
    if args.cmd == "travel-times":
        return travel_time.run(args)
    if args.cmd == "events-check":
        return events.run(args.warehouse)
    if args.cmd == "graph":
        return _graph(args)
    if args.cmd == "claims":
        return _claims(args)
    if args.cmd == "coverage":
        return _coverage(args)
    if args.cmd == "web-check":
        return web_check.run(args.build)
    if args.cmd == "web-data":
        from serving.web_data import run as web_data  # loads the API only when asked

        return web_data(str(args.warehouse or warehouse_path()), args.out, args.preview)
    if args.cmd == "coverage-requests":
        return _coverage_requests(args)
    if args.cmd == "candidates":
        return candidates_cli.run(args)
    if args.cmd == "gazetteer":
        return _gazetteer(args)
    if args.cmd == "eval":
        if args.suite == "discovery":
            from ai.evals.search import discovery

            return discovery.main(str(args.warehouse or warehouse_path()))
        from ai.evals.search import run as search_eval  # loads the AI code only when asked

        return search_eval.main(
            str(args.warehouse or warehouse_path()), args.mode, args.limit, args.record, args.misses
        )
    if args.cmd in ("fetch", "run"):
        try:
            out = fetch_source(args.source_id, where_override=args.where)
        except SchemaChanged as e:
            print(f"FAIL {e}", file=sys.stderr)
            return 2
        m = out.manifest
        print(json.dumps({k: m[k] for k in ("source_id", "fetch_ts", "rows", "unchanged", "watermark")}))
        print(f"manifest: {out.manifest_path}  mode={m['request']['params']['mode']}")
        if args.cmd == "fetch":
            return 0
    res = stage_latest(args.source_id)
    print(f"staged: {res.path or '(unchanged, skipped)'} rows={res.rows} run_id={res.run_id}")
    return 0


def _graph(args: argparse.Namespace) -> int:
    import duckdb

    db = args.warehouse or warehouse_path()
    if not Path(db).is_file():
        print(f"FAIL warehouse {db} not found; run the pipeline and dbt first", file=sys.stderr)
        return 2
    try:
        with duckdb.connect(str(db)) as con:
            nodes, edges = graph.build(con)
    except (graph.GraphError, duckdb.Error) as exc:
        print(f"FAIL {exc}", file=sys.stderr)
        return 2
    print(f"ok  {nodes} node(s), {edges} edge(s)")
    return 0


def _claims(args: argparse.Namespace) -> int:
    import duckdb

    db = args.warehouse or warehouse_path()
    if not Path(db).is_file():
        print(f"FAIL warehouse {db} not found; run the pipeline and dbt first", file=sys.stderr)
        return 2
    try:
        with duckdb.connect(str(db)) as con:
            done = observations.build(con, args.domain, args.release, list(load_registry()))
    except (ValueError, OSError, duckdb.Error) as exc:
        print(f"FAIL {exc}", file=sys.stderr)
        return 2
    print("ok  " + ", ".join(f"{n} {what}" for what, n in done.items()))
    return 0


def _coverage(args: argparse.Namespace) -> int:
    import duckdb

    db = args.warehouse or warehouse_path()
    if not Path(db).is_file():
        print(f"FAIL warehouse {db} not found; run the pipeline and dbt first", file=sys.stderr)
        return 2
    try:
        with duckdb.connect(str(db), read_only=True) as con:
            results = coverage.check_all(con, place_id=args.place, topic_id=args.topic)
    except (coverage.CoverageError, duckdb.Error) as exc:
        print(f"FAIL {exc}", file=sys.stderr)
        return 2
    for r in results:
        print(f"{'covered' if r.covered else 'gap':8} {r.topic_id:24} {r.place_id}")
    reasons: dict[str, int] = {}
    for r in results:
        for m in r.missing:
            reasons[m] = reasons.get(m, 0) + 1
    print(f"{sum(r.covered for r in results)} of {len(results)} topic and place pairs are covered")
    for reason, n in sorted(reasons.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"  {n:5} {reason}")
    return 0


def _coverage_requests(args: argparse.Namespace) -> int:
    import duckdb

    db = args.warehouse or warehouse_path()
    if not Path(db).is_file():
        print(f"FAIL warehouse {db} not found; run the pipeline and dbt first", file=sys.stderr)
        return 2
    with duckdb.connect(str(db)) as con:
        added, bad = coverage.import_requests(con)
        counts = coverage.request_counts(con)
    print(f"{added} new request(s)")
    for c in counts:
        print(f"{c['requests']:5}  {c['topic_id'] or '-':24} {c['place_id'] or '-'}")
    for problem in bad:
        print(f"FAIL {problem}", file=sys.stderr)
    return 1 if bad else 0


def _gazetteer(args: argparse.Namespace) -> int:
    import duckdb

    db = args.warehouse or warehouse_path()
    if not Path(db).is_file():
        # Checked first: connecting would create an empty warehouse at a mistyped path.
        print(f"FAIL warehouse {db} not found; run the pipeline and dbt first", file=sys.stderr)
        return 2
    try:
        con = duckdb.connect(str(db), read_only=args.gz_cmd == "lookup")
    except duckdb.IOException as exc:
        print(f"FAIL cannot open warehouse {db}: {exc}", file=sys.stderr)
        return 2
    try:
        if args.gz_cmd == "build":
            n = gazetteer.build(con)
            print(f"ok  {n} alias(es) written to {gazetteer.ALIAS_TABLE}")
            return 0
        matches = gazetteer.lookup(con, args.text)
    except gazetteer.GazetteerError as exc:
        print(f"FAIL {exc}", file=sys.stderr)
        return 2
    finally:
        con.close()
    if not matches:
        print(f"no match for {args.text!r}")
        return 1
    for m in matches:
        print(f"{m.place_id:32} {m.place_type:12} {m.canonical_name}  (matched {m.matched})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
