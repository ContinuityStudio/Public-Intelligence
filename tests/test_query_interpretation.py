from __future__ import annotations

import json
from types import SimpleNamespace

import duckdb
import pytest

from ai.client import AIClient
from ai.evals.search import run as search_eval
from ai.query.interpret import interpret, system_prompt
from ai.query.schema import output_format
from pi_platform import cli
from pi_platform.config import taxonomy_path
from pi_platform.gazetteer.store import build
from pi_platform.taxonomy.schema import load_taxonomy


@pytest.fixture(scope="module")
def warehouse(fixture_warehouse, tmp_path_factory):
    path = fixture_warehouse.copy(tmp_path_factory.mktemp("query") / "wh.duckdb")
    with duckdb.connect(str(path)) as con:
        build(con)
    return path


@pytest.fixture
def con(warehouse):
    with duckdb.connect(str(warehouse), read_only=True) as c:
        yield c


class Model:
    """Answers every call with one fixed response and keeps the requests."""

    def __init__(self, answer, stop_reason="end_turn"):
        self.answer, self.stop_reason, self.calls = answer, stop_reason, []

    def create(self, **params):
        self.calls.append(params)
        text = self.answer if isinstance(self.answer, str) else json.dumps(self.answer)
        return SimpleNamespace(
            model="m", stop_reason=self.stop_reason, content=[SimpleNamespace(type="text", text=text)]
        )

    def client(self, tmp_path):
        return AIClient(client=SimpleNamespace(beta=SimpleNamespace(messages=self)), log_path=tmp_path / "log.jsonl")


def _answer(places=(), topics=(), period=None, intent="overview"):
    return {
        "places": [{"typed": t, "proposed": p} for t, p in places],
        "topics": [{"typed": t, "proposed": p} for t, p in topics],
        "period": period,
        "intent": intent,
    }


def _ask(con, tmp_path, query, answer, **kw):
    return interpret(con, query, Model(answer, **kw).client(tmp_path))


# --- the model proposes, code decides ------------------------------------------------


def test_corrected_spelling_resolves_and_is_shown(con, tmp_path):
    answer = _answer([("Khayelisha", "Khayelitsha")], [("Watr leak", "water")])
    got = _ask(con, tmp_path, "Watr leak Khayelisha", answer)
    assert [o.name for o in got.places[0].options] == ["Khayelitsha"]
    assert got.places[0].corrected_to == "Khayelitsha"
    assert got.topics == ("water_and_sanitation",)
    assert got.interpreted_by == "model"


def test_typed_words_win_over_the_proposal(con, tmp_path):
    got = _ask(con, tmp_path, "water in Langa", _answer([("Langa", "Nyanga")]))
    assert [o.name for o in got.places[0].options] == ["Langa"]


def test_names_the_model_makes_up_stay_unresolved(con, tmp_path):
    got = _ask(con, tmp_path, "crime in Atlantis Dunes",
               _answer([("Atlantis Dunes", "Atlantis Dunes Estate")], [("crime", "safety")]))
    assert got.places == () and got.topics == ()
    assert got.unresolved_places == ("Atlantis Dunes",)
    assert got.unresolved_topics == ("crime",)


def test_out_of_area_is_not_covered_yet(con, tmp_path):
    got = _ask(con, tmp_path, "Water leak Durban North", _answer([("Durban North", None)], [("Water leak", "water")]))
    assert got.status == "not_covered"
    assert got.message.startswith("Not covered yet")
    # A ward number after a place we do not know is not one of our wards.
    got = _ask(con, tmp_path, "Water outage Polokwane Ward 10", _answer([("Polokwane Ward 10", None)]))
    assert got.status == "not_covered" and got.place_ids == []


def test_no_place_asks_for_one(con, tmp_path):
    assert _ask(con, tmp_path, "water leaks", _answer([], [("water leaks", "water")])).status == "needs_place"


def test_ambiguity_is_shown_not_settled(con, tmp_path):
    kinds = lambda got: [a.kind for a in got.ambiguities]  # noqa: E731
    got = _ask(con, tmp_path, "water in Delft", _answer([("Delft", "Delft")]))
    assert kinds(got) == ["several_places"] and len(got.places[0].options) == 9
    assert kinds(_ask(con, tmp_path, "water in Kaapstad", _answer([("Kaapstad", None)]))) == ["broad_place"]
    got = _ask(con, tmp_path, "water in Khayelitsha by ward", _answer([("Khayelitsha", None)]))
    assert kinds(got) == ["spans_multiple_wards"]
    got = _ask(con, tmp_path, "water in Kommetjie Ward 61", _answer([("Kommetjie Ward 61", None)]))
    assert kinds(got) == [] and got.place_ids == ["cct:ward:2026:061"]
    got = _ask(con, tmp_path, "water in Kommetjie Ward 92", _answer([("Kommetjie Ward 92", None)]))
    assert kinds(got) == ["ward_outside_place"] and got.place_ids == ["cct:ward:2026:092"]


@pytest.mark.parametrize(("query", "start", "end", "kept"), [
    ("water Langa 2025", "2025-01-01", "2025-12-31", True),
    ("water Langa 2024/25", "2024-07-01", "2025-06-30", True),
    ("water Langa last year", "2025-01-01", "2025-12-31", False),  # a year nobody typed
    ("water Langa 2025", "2025-12-31", "2025-01-01", False),
    ("water Langa 2025", "2025-02-30", "2025-12-31", False),
])  # fmt: skip
def test_period_is_checked_against_the_query(con, tmp_path, query, start, end, kept):
    got = _ask(con, tmp_path, query, _answer([("Langa", None)], period={"start": start, "end": end}))
    assert got.period == ((start, end) if kept else None)
    assert ("period_unclear" in [a.kind for a in got.ambiguities]) is not kept


# --- failures ------------------------------------------------------------------------


@pytest.mark.parametrize(("answer", "stop"), [
    ("", "refusal"), ("{}", "schema_enforcement_failed"), ("not json", "end_turn"), ('{"places": []}', "end_turn"),
])  # fmt: skip
def test_failed_call_falls_back_to_rules(con, tmp_path, answer, stop):
    got = _ask(con, tmp_path, "water leak in Langa", answer, stop_reason=stop)
    assert got.interpreted_by == "rules" and got.notes
    assert [o.name for o in got.places[0].options] == ["Langa"]
    assert got.topics == ("water_and_sanitation",)


# --- the request ---------------------------------------------------------------------


def test_only_the_query_varies_and_personal_details_are_not_sent(con, tmp_path):
    model = Model(_answer())
    ai = model.client(tmp_path)
    interpret(con, "water at 12 Main Road Langa, mail me@example.org", ai)
    interpret(con, "power in Parow", ai)
    first, second = model.calls
    assert first["system"] == second["system"]
    assert first["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert "me@example.org" not in str(first["messages"]) and "12 Main Road" not in str(first["messages"])
    assert first["output_config"]["effort"] == "low"
    assert "me@example.org" not in (tmp_path / "log.jsonl").read_text()


def test_prompt_lists_places_and_topics(con):
    text = system_prompt(con, load_taxonomy(taxonomy_path()))[0]["text"]
    assert "\nKhayelitsha\n" in text and "\nKaapstad\n" in text and "water_and_sanitation:" in text


def test_schema_is_closed_and_every_field_is_required():
    def objects(node):
        if isinstance(node, dict):
            if node.get("type") == "object":
                yield node
            for v in node.values():
                yield from objects(v)

    for obj in objects(output_format()["schema"]):
        assert obj["additionalProperties"] is False
        assert set(obj["required"]) == set(obj["properties"])


# --- evals ---------------------------------------------------------------------------


def test_recorded_eval_runs_the_real_path(warehouse, capsys):
    assert cli.main(["eval", "search", "--mode", "recorded", "--warehouse", str(warehouse), "--misses"]) == 0
    out = capsys.readouterr().out
    assert "origin: " in out
    report = json.loads(out[out.index("{") : out.rindex("}") + 1])
    assert report["queries"] >= 30 and report["model_not_used"] == 0
    assert report["wrongly_resolved"] == []


def test_rules_baseline_never_resolves_a_wrong_place(con):
    report = search_eval.score(con, search_eval.load_gold(), lambda q: interpret(con, q))
    assert report.queries == 225
    assert report.wrongly_resolved == []
    assert report.by_category["out_of_area"] == [25, 25]
    assert report.accuracy("places") >= 0.85
    assert report.accuracy("period") >= 0.95


def test_eval_counts_a_wrong_place(con, tmp_path):
    item = next(i for i in search_eval.load_gold() if i["query"] == "Water leak in Johannesburg CBD")
    wrong = Model(_answer([("Johannesburg CBD", "Langa")])).client(tmp_path)
    report = search_eval.score(con, [item], lambda q: interpret(con, q, wrong))
    assert report.wrongly_resolved == [item["query"]]


def test_recordings_must_match_the_prompt_version(tmp_path):
    path = tmp_path / "r.json"
    path.write_text(json.dumps({"prompt_version": "0", "responses": {}}))
    with pytest.raises(search_eval.RecordingError, match="record again"):
        search_eval.load_recordings(path)
