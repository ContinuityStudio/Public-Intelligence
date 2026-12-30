"""Score the question agent on answers.yaml (AI-04).

Reports how many results are right and how many sentences of a summary cite a claim we hold. One
number is a hard gate: unverified material in an answer must be 0.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import duckdb
import yaml

from ai.agent.assemble import Evidence, assemble
from ai.agent.summary import Summary, summarise
from ai.client import AIClient
from ai.narrative.validate import MARKER, sentences
from ai.query.interpret import interpret
from pi_platform.claims.store import get_claims
from pi_platform.coverage.store import check_all

QUESTIONS = Path(__file__).parent / "answers.yaml"


@dataclass
class AnswerReport:
    questions: int = 0
    correct: int = 0
    wrong: list[str] = field(default_factory=list)
    unverified: list[str] = field(default_factory=list)  # must stay empty
    without_path: list[str] = field(default_factory=list)  # shown claims that the graph path does not reach
    summaries: int = 0
    refused_summaries: int = 0
    sentences: int = 0
    cited: int = 0

    @property
    def correctness(self) -> float:
        return self.correct / self.questions if self.questions else 0.0

    @property
    def citation_rate(self) -> float | None:
        return self.cited / self.sentences if self.sentences else None


def load_questions(path: Path = QUESTIONS) -> list[dict[str, Any]]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))["questions"]


def unverified_material(got: Evidence, summary: Summary | None, claim_ids: set[int], registry: set[str]) -> list[str]:
    """Anything in the answer that does not come from the claims store and a registered source."""
    found = [f"claim {c['claim_id']}" for c in got.claims if c["claim_id"] not in claim_ids]
    found += [f"source {s}" for c in got.claims for e in c["evidence"] for s in e["source_ids"] if s not in registry]
    shown = [*(c["text"] for c in got.claims), *(n["label"] for n in got.nodes), summary.text if summary else ""]
    answer = " ".join(shown)
    found += [c["url"] for c in got.candidates if c["url"] in answer or (c["publisher"] or "\0") in answer
              or (c["title"] or "\0") in answer]
    if got.state in ("not_covered", "needs_place") and (got.claims or summary):
        found.append("an answer without covered evidence")
    return found


def score(
    con: duckdb.DuckDBPyConnection, registry: set[str], ai: AIClient | None = None,
    questions: list[dict[str, Any]] | None = None,
) -> AnswerReport:
    """Queries go through the keyword rules, so this scores the agent and not the interpreter."""
    report, coverage = AnswerReport(), check_all(con)
    claims = {c["claim_id"]: c for c in get_claims(con)}
    for item in questions or load_questions():
        got = assemble(con, interpret(con, item["q"]), coverage=coverage)
        wards = {f"cct:ward:2026:{w}" for w in item.get("wards", [])}
        expected = {i for i, c in claims.items() if (c["geography"] or {}).get("place_id") in wards}
        shown = {c["claim_id"] for c in got.claims}
        report.questions += 1
        if got.state == item["state"] and shown == expected:
            report.correct += 1
        else:
            report.wrong.append(f"{item['q']}: {got.state}, claims {sorted(shown)}")
        if not {f"Claim:{i}" for i in shown} <= {n["node_id"] for n in got.nodes}:
            report.without_path.append(item["q"])

        summary = None
        if ai is not None and got.claims:
            summary = summarise(got.claims, ai)
            report.summaries += summary is not None
            report.refused_summaries += summary is None
        if summary:
            found = sentences(summary.text)
            report.sentences += len(found)
            report.cited += sum(bool(m := MARKER.findall(s)) and {int(i) for i in m} <= shown for s in found)
        report.unverified += [f"{item['q']}: {x}" for x in unverified_material(got, summary, set(claims), registry)]
    return report
