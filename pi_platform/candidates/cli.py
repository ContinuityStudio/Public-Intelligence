"""pi candidates list | find | review | promote | reject"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import duckdb

from pi_platform.candidates import store
from pi_platform.config import registry_drafts_dir, warehouse_path


def add_parser(sub) -> None:
    p = sub.add_parser("candidates", help="review sources found by searches that are not verified yet")
    cmds = p.add_subparsers(dest="candidates_cmd", required=True)
    s = cmds.add_parser("list", help="list candidates, most requested first")
    s.add_argument("--status", choices=["candidate", "in_review", "verified", "rejected"])
    s.add_argument("--warehouse", help="path to DuckDB warehouse file")
    s = cmds.add_parser("find", help="ask the allowed sites for records about something we do not cover")
    what = s.add_mutually_exclusive_group(required=True)
    what.add_argument("query", nargs="?", help='a search, for example "electricity in Khayelitsha"')
    what.add_argument("--requested", type=int, metavar="N", help="the N gaps that most people asked for")
    s.add_argument("--web", action="store_true", help="also search the web with the Claude API; this costs money")
    s.add_argument("--warehouse", help="path to DuckDB warehouse file")
    for name, text in (
        ("review", "start the review of a candidate"),
        ("promote", "mark a reviewed candidate as verified and write a draft registry entry"),
        ("reject", "reject a candidate; the reason is kept"),
    ):
        s = cmds.add_parser(name, help=text)
        s.add_argument("candidate_id", type=int)
        s.add_argument("--reviewer", required=True)
        s.add_argument("--warehouse", help="path to DuckDB warehouse file")
        if name == "reject":
            s.add_argument("--reason", required=True)
        if name == "promote":
            s.add_argument("--registry-id", required=True, help="id of the new registry entry, lower snake_case")
            s.add_argument("--publisher", help="needed when the candidate has none")
            s.add_argument("--licence", help="needed when the candidate has none")


def run(args: argparse.Namespace) -> int:
    db = args.warehouse or warehouse_path()
    if not Path(db).is_file():
        print(f"FAIL warehouse {db} not found", file=sys.stderr)
        return 2
    try:
        with duckdb.connect(str(db)) as con:
            store.create_schema(con)
            return _find(con, args) if args.candidates_cmd == "find" else _run(con, args)
    except (store.CandidateError, duckdb.IOException) as exc:
        print(f"FAIL {exc}", file=sys.stderr)
        return 2


def _find(con: duckdb.DuckDBPyConnection, args: argparse.Namespace) -> int:
    import httpx  # the AI code and the network are loaded only when asked

    from ai.client import AIClient
    from ai.discovery.discover import discover, requested_gaps
    from ai.discovery.fetch import PoliteFetcher, load_allowlist
    from ai.query.interpret import interpret
    from pi_platform.coverage.store import check_all

    texts = [args.query] if args.query else requested_gaps(con, args.requested)
    coverage, found = check_all(con), 0
    with httpx.Client() as client:
        fetcher = PoliteFetcher(load_allowlist(), client)
        for text in texts:
            query = interpret(con, text)
            report = discover(con, query, fetcher, ai=AIClient() if args.web else None, coverage=coverage)
            found += len(report.candidates)
            print(f"{len(report.candidates):>3} found  {text}" + (f"  ({query.message})" if query.message else ""))
            for reason in report.skipped:
                print(f"    skipped: {reason}")
    print(f"{found} candidate(s) stored after {len(fetcher.requested)} request(s). A person has to review each one.")
    return 0


def _run(con: duckdb.DuckDBPyConnection, args: argparse.Namespace) -> int:
    if args.candidates_cmd == "list":
        rows = store.list_candidates(con, args.status)
        for c in rows:
            print(f"{c['candidate_id']:>5}  {c['request_count']:>4}x  {c['status']:10} {c['url']}")
        print(f"{len(rows)} candidate(s). None of them is evidence until its registry entry is merged.")
        accepted, decided = store.acceptance(con)
        if decided:
            print(f"Reviewers accepted {accepted} of the {decided} that they decided on ({accepted / decided:.0%}).")
    elif args.candidates_cmd == "review":
        store.start_review(con, args.candidate_id, args.reviewer)
        print(f"ok  candidate {args.candidate_id} is in review")
    elif args.candidates_cmd == "reject":
        store.reject(con, args.candidate_id, args.reviewer, args.reason)
        print(f"ok  candidate {args.candidate_id} is rejected")
    else:
        path = store.promote(con, args.candidate_id, args.reviewer, args.registry_id, registry_drafts_dir(),
                             publisher=args.publisher, licence=args.licence)
        print(f"ok  candidate {args.candidate_id} is verified. Draft registry entry: {path}")
    return 0
