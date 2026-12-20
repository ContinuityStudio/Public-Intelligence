"""Command line: pi registry-check | fetch | stage | run | gates-check | contract-check"""

from __future__ import annotations

import argparse
import json
import sys

from pi_platform.contracts import check as contracts
from pi_platform.gates import check as gates
from pi_platform.pipeline import fetch_source, stage_latest
from pi_platform.registry.loader import load_registry
from pi_platform.validation.fields import SchemaChanged


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="pi")
    sub = p.add_subparsers(dest="cmd", required=True)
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
    args = p.parse_args(argv)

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


if __name__ == "__main__":
    sys.exit(main())
