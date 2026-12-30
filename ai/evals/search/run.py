"""Score query interpretation against the gold set (AI-02).

Three ways to run it:

- rules: the keyword interpreter. Free, no network. This is the baseline.
- recorded: replays saved model responses through the real client wrapper. CI uses this.
- live: calls the model. Costs money and needs credentials. `--record` saves the responses.

The number that must stay at 0 is `wrongly resolved`: a query that got a place the person did not ask
for. A place reported as unresolved is a miss, not a mistake.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import duckdb
import yaml

from ai.client import AIClient, AIResult
from ai.query.interpret import PROMPT_VERSION, interpret
from ai.query.resolve import match_place
from ai.query.schema import QueryResult
from pi_platform.gazetteer.store import GazetteerError, lookup

HERE = Path(__file__).parent
GOLD = HERE / "query_interpretation.yaml"
RECORDINGS = HERE / "recordings" / "query_interpretation.json"
GOLD_AMBIGUITIES = {"spans_multiple_wards", "broad_place"}
FIELDS = ("places", "topics", "period", "intent", "ambiguities", "outcome")


class RecordingError(RuntimeError):
    pass


def load_gold(path: Path = GOLD) -> list[dict[str, Any]]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))["queries"]


def load_recordings(path: Path = RECORDINGS) -> dict[str, Any]:
    doc = json.loads(path.read_text(encoding="utf-8"))
    if doc["prompt_version"] != PROMPT_VERSION:
        raise RecordingError(
            f"recordings are for prompt version {doc['prompt_version']}, the code has {PROMPT_VERSION}; record again"
        )
    return doc


class ReplayMessages:
    """Stands in for `client.beta.messages`. Same request path as live, no network."""

    def __init__(self, responses: dict[str, Any], model: str):
        self.responses, self.model = responses, model

    def create(self, **params: Any) -> Any:
        query = params["messages"][-1]["content"].removeprefix("<query>").removesuffix("</query>")
        if query not in self.responses:
            raise RecordingError(f"no recorded response for {query!r}")
        text = json.dumps(self.responses[query], ensure_ascii=False)
        return SimpleNamespace(
            model=self.model, stop_reason="end_turn", content=[SimpleNamespace(type="text", text=text)]
        )


def replay_client(recordings: dict[str, Any], log_path: Path) -> AIClient:
    messages = ReplayMessages(recordings["responses"], recordings["model"])
    return AIClient(client=SimpleNamespace(beta=SimpleNamespace(messages=messages)), log_path=log_path)


class RecordingClient(AIClient):
    """A live client that keeps the last answer, so it can be saved."""

    last: AIResult | None = None

    def call(self, **kwargs: Any) -> AIResult:
        self.last = super().call(**kwargs)
        return self.last


@dataclass
class Report:
    queries: int = 0
    correct: dict[str, int] = field(default_factory=lambda: dict.fromkeys(FIELDS, 0))
    by_category: dict[str, list[int]] = field(default_factory=dict)  # places correct, scored
    not_in_gazetteer: list[str] = field(default_factory=list)
    unresolved: list[str] = field(default_factory=list)
    wrongly_resolved: list[str] = field(default_factory=list)
    model_not_used: int = 0
    misses: list[str] = field(default_factory=list)

    @property
    def scored(self) -> int:
        """Queries whose expected places the gazetteer can answer, plus those outside the area."""
        return self.queries - len(self.not_in_gazetteer)

    def accuracy(self, name: str) -> float:
        total = self.scored if name in ("places", "outcome", "ambiguities") else self.queries
        return self.correct[name] / total if total else 0.0

    def as_dict(self) -> dict[str, Any]:
        return {
            "queries": self.queries,
            "accuracy": {f: round(self.accuracy(f), 3) for f in FIELDS},
            "places_by_category": {c: f"{a}/{b}" for c, (a, b) in sorted(self.by_category.items())},
            "wrongly_resolved": self.wrongly_resolved,
            "unresolved": len(self.unresolved),
            "not_in_gazetteer": len(self.not_in_gazetteer),
            "model_not_used": self.model_not_used,
        }


def _expected_ids(con: duckdb.DuckDBPyConnection, item: dict[str, Any]) -> set[str] | None:
    """Place ids for the expected names, or None when the gazetteer does not hold one of them."""
    ids: set[str] = set()
    if item["expected_outcome"] == "not_covered":
        return ids
    for name in item["expected_places"]:
        hits, _ = match_place(con, name)
        if not hits:
            return None
        ids |= {h.place_id for h in hits}
    return ids


def _period(item: dict[str, Any]) -> tuple[str, str] | None:
    p = item["expected_period"]
    return None if p == "latest" else (str(p["start"]), str(p["end"]))


def score_one(con: duckdb.DuckDBPyConnection, item: dict[str, Any], got: QueryResult, report: Report) -> None:
    query = item["query"]
    report.queries += 1
    expected = _expected_ids(con, item)
    ids = set(got.place_ids)
    # When a name is missing from the gazetteer, any place at all for a one-place query is a wrong one.
    allowed = expected if expected is not None else {
        h.place_id for name in item["expected_places"] for h in lookup(con, name)
    }  # fmt: skip
    if ids - allowed:
        report.wrongly_resolved.append(query)

    ok = {
        "topics": set(got.topics) == set(item["expected_topics"]),
        "period": got.period == _period(item),
        "intent": got.intent == item["expected_intent"],
    }
    if expected is None:
        report.not_in_gazetteer.append(query)
    else:
        ok["places"] = ids == expected
        kinds = {a.kind for a in got.ambiguities} & GOLD_AMBIGUITIES
        ok["ambiguities"] = kinds == set(item["expected_ambiguities"])
        ok["outcome"] = (got.status == "not_covered") == (item["expected_outcome"] == "not_covered")
        tally = report.by_category.setdefault(item["category"], [0, 0])
        tally[0] += ok["places"]
        tally[1] += 1
        if expected - ids:
            report.unresolved.append(query)
    for name, good in ok.items():
        report.correct[name] += good
    if not all(ok.values()):
        report.misses.append(f"{query} [{', '.join(n for n, good in ok.items() if not good)}]")


def score(
    con: duckdb.DuckDBPyConnection, items: list[dict[str, Any]], run: Callable[[str], QueryResult]
) -> Report:
    report = Report()
    for item in items:
        got = run(item["query"])
        report.model_not_used += got.interpreted_by == "rules"
        score_one(con, item, got, report)
    return report


def save_recordings(path: Path, responses: dict[str, Any], model: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = {"origin": "live", "model": model, "prompt_version": PROMPT_VERSION, "responses": responses}
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main(
    warehouse: str, mode: str, limit: int | None = None, record: bool = False, show_misses: bool = False
) -> int:
    items = load_gold()
    ai: AIClient | None = None
    if mode == "recorded":
        recordings = load_recordings()
        items = [i for i in items if i["query"] in recordings["responses"]]
        ai = replay_client(recordings, Path(warehouse).parent / "ai_replay.jsonl")
        print(f"recorded responses: {len(items)}, origin: {recordings['origin']}")
    elif mode == "live":
        ai = RecordingClient()
    items = items[:limit] if limit else items

    responses: dict[str, Any] = {}

    def run(query: str) -> QueryResult:
        result = interpret(con, query, ai)
        if record and mode == "live" and result.interpreted_by == "model":
            responses[query] = json.loads(ai.last.text)
        return result

    try:
        with duckdb.connect(warehouse, read_only=True) as con:
            report = score(con, items, run)
    except (GazetteerError, RecordingError, duckdb.Error) as exc:
        print(f"FAIL {exc}")
        return 2
    if responses:
        save_recordings(RECORDINGS, responses, ai.model)
    print(json.dumps(report.as_dict(), ensure_ascii=False, indent=2))
    if show_misses:
        print("\n".join(report.misses))
    return 1 if report.wrongly_resolved else 0
