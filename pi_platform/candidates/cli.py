"""pi candidates list | review | promote | reject"""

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
            return _run(con, args)
    except (store.CandidateError, duckdb.IOException) as exc:
        print(f"FAIL {exc}", file=sys.stderr)
        return 2


def _run(con: duckdb.DuckDBPyConnection, args: argparse.Namespace) -> int:
    if args.candidates_cmd == "list":
        rows = store.list_candidates(con, args.status)
        for c in rows:
            print(f"{c['candidate_id']:>5}  {c['request_count']:>4}x  {c['status']:10} {c['url']}")
        print(f"{len(rows)} candidate(s). None of them is evidence until its registry entry is merged.")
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
