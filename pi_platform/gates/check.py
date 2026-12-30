"""gates-check: read every domains/*/question.yaml and report the five feasibility gates.

Without --require-pass: validates structure and prints status (CI on every change).
With --require-pass: exits non-zero unless every gate is 'pass' and signed, and every source
the topic pack lists has an allowed licence or a recorded written permission (prod deploy).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from pi_platform.config import domains_dir
from pi_platform.registry.licences import LicenceEntry, licence_problem, load_licences
from pi_platform.registry.loader import load_registry
from pi_platform.registry.schema import SourceSpec

GATES = ("data", "method", "value", "safety", "sustainability")
STATUSES = {"pass", "fail", "pending"}
REQUIRED_KEYS = ("id", "question", "users", "gates")
SIGNATURE = {"data": "signed_by", "method": "domain_reviewer"}


@dataclass
class GateReport:
    file: Path
    question_id: str
    statuses: dict[str, str]
    errors: list[str]

    @property
    def all_pass(self) -> bool:
        return not self.errors and all(s == "pass" for s in self.statuses.values())


def check_file(path: Path) -> GateReport:
    errors: list[str] = []
    doc = yaml.safe_load(path.read_text()) or {}
    for key in REQUIRED_KEYS:
        if key not in doc:
            errors.append(f"missing key '{key}'")
    gates = doc.get("gates") or {}
    statuses: dict[str, str] = {}
    for gate in GATES:
        g = gates.get(gate)
        if not isinstance(g, dict):
            errors.append(f"gate '{gate}' missing")
            continue
        status = g.get("status")
        if status not in STATUSES:
            errors.append(f"gate '{gate}' has invalid status {status!r}")
            continue
        statuses[gate] = status
        sig = SIGNATURE.get(gate)
        if status == "pass" and sig and not g.get(sig):
            errors.append(f"gate '{gate}' is pass but '{sig}' is empty")
    return GateReport(path, str(doc.get("id", path.parent.name)), statuses, errors)


def licence_blocks(path: Path, registry: dict[str, SourceSpec], licences: dict[str, LicenceEntry]) -> list[str]:
    """Reasons the sources of one question.yaml may not feed a release."""
    sources = (yaml.safe_load(path.read_text()) or {}).get("sources") or []
    if not sources:
        return ["question.yaml lists no `sources`, so licences cannot be checked"]
    problems: list[str] = []
    for sid in sources:
        if sid not in registry:
            problems.append(f"source '{sid}' is not in the registry")
        elif problem := licence_problem(registry[sid], licences):
            problems.append(problem)
    return problems


def run(require_pass: bool = False, root: Path | None = None) -> int:
    root = root or domains_dir()
    files = sorted(root.glob("*/question.yaml"))
    if not files:
        print(f"No question.yaml files under {root}")
        return 1
    code = 0
    registry = load_registry() if require_pass else {}
    licences = load_licences() if require_pass else {}
    for f in files:
        r = check_file(f)
        row = "  ".join(f"{g}={r.statuses.get(g, '?')}" for g in GATES)
        print(f"{r.question_id:45} {row}")
        for e in r.errors:
            print(f"  ERROR {f}: {e}")
            code = 1
        if require_pass and not r.all_pass:
            print(f"  BLOCKED: {r.question_id} cannot be released until every gate is pass.")
            code = 1
        if require_pass:
            for problem in licence_blocks(f, registry, licences):
                print(f"  BLOCKED: {problem}")
                code = 1
    return code
