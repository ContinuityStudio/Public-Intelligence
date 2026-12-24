from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from anthropic.types.beta import BetaMessage

from ai.client import (
    FALLBACK_BETA,
    AIClient,
    AIRefusal,
    AITruncated,
    AIUnexpectedStop,
    input_hash,
)

REQUIRED_FIELDS = {
    "ts",
    "run_id",
    "touchpoint",
    "prompt_id",
    "prompt_version",
    "model_requested",
    "model_served",
    "input_hash",
    "output",
    "usage",
    "latency_ms",
    "stop_reason",
    "stop_details",
    "request_id",
    "fallback_used",
}


class ExplodingContent(list):
    """Content that fails the test if anyone reads it."""

    def __iter__(self):
        raise AssertionError("content was read after a stop that has no usable answer")


class StubMessages:
    def __init__(self, response: Any = None, error: Exception | None = None):
        self.response = response
        self.error = error
        self.calls: list[dict[str, Any]] = []

    def create(self, **params: Any) -> Any:
        self.calls.append(params)
        if self.error:
            raise self.error
        return self.response


def _stub(response: Any = None, error: Exception | None = None) -> tuple[SimpleNamespace, StubMessages]:
    messages = StubMessages(response, error)
    return SimpleNamespace(beta=SimpleNamespace(messages=messages)), messages


def _message(stop_reason: str = "end_turn", content: Any = None, **extra: Any) -> BetaMessage:
    """A real SDK response object, built locally: no network."""
    data = {
        "id": "msg_test",
        "type": "message",
        "role": "assistant",
        "model": "claude-opus-5-5",
        "content": [{"type": "text", "text": "Khayelitsha, water"}] if content is None else content,
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": 120, "output_tokens": 8, "cache_read_input_tokens": 100},
    }
    data.update(extra)
    return BetaMessage.model_validate(data)


def _client(tmp_path: Path, response: Any = None, error: Exception | None = None):
    stub, messages = _stub(response, error)
    log = tmp_path / "calls.jsonl"
    return AIClient(client=stub, log_path=log, run_id="run-1"), messages, log


def _call(ai: AIClient, **overrides: Any):
    kwargs = {
        "touchpoint": "G",
        "prompt_id": "query_interpretation",
        "prompt_version": "v1",
        "messages": [{"role": "user", "content": "water cut Khayelitsha"}],
        "system": "Interpret the query.",
        "effort": "low",
    }
    kwargs.update(overrides)
    return ai.call(**kwargs)


def _records(log: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]


def test_successful_call_is_logged_with_every_field(tmp_path):
    ai, messages, log = _client(tmp_path, _message())
    res = _call(ai)

    assert res.text == "Khayelitsha, water"
    assert res.stop_reason == "end_turn"
    [rec] = _records(log)
    assert REQUIRED_FIELDS <= set(rec)
    assert rec["run_id"] == "run-1"
    assert (rec["touchpoint"], rec["prompt_id"], rec["prompt_version"]) == ("G", "query_interpretation", "v1")
    assert rec["model_requested"] == rec["model_served"] == "claude-opus-5-5"
    assert rec["output"] == {"text": "Khayelitsha, water", "tool_uses": []}
    assert rec["usage"]["input_tokens"] == 120 and rec["usage"]["output_tokens"] == 8
    assert rec["usage"]["cache_read_input_tokens"] == 100
    assert rec["stop_reason"] == "end_turn" and rec["stop_details"] is None
    assert rec["request_id"] == "msg_test"
    assert rec["fallback_used"] is False
    assert isinstance(rec["latency_ms"], int) and rec["latency_ms"] >= 0
    assert rec["input_hash"].startswith("sha256:")


def test_request_parameters(tmp_path):
    ai, messages, _ = _client(tmp_path, _message())
    _call(ai, output_format={"type": "json_schema", "schema": {"type": "object"}})
    [params] = messages.calls
    assert params["model"] == "claude-opus-5-5"
    assert params["output_config"] == {"effort": "low", "format": {"type": "json_schema", "schema": {"type": "object"}}}
    assert params["betas"] == [FALLBACK_BETA] and params["fallbacks"] == "default"
    assert "thinking" not in params  # Opus 5.5: thinking is always on; effort is the control


def test_fallbacks_can_be_turned_off(tmp_path):
    ai, messages, _ = _client(tmp_path, _message())
    _call(ai, fallbacks=None)
    assert "betas" not in messages.calls[0] and "fallbacks" not in messages.calls[0]


def test_refusal_raises_without_reading_content(tmp_path):
    response = SimpleNamespace(
        id="msg_r",
        model="claude-opus-5-5",
        stop_reason="refusal",
        stop_details=SimpleNamespace(type="refusal", category="cyber", explanation="x"),
        usage=SimpleNamespace(input_tokens=50, output_tokens=0, iterations=None),
        content=ExplodingContent(),
    )
    ai, _, log = _client(tmp_path, response)
    with pytest.raises(AIRefusal, match="category=cyber") as exc:
        _call(ai)
    [rec] = _records(log)
    assert rec["stop_reason"] == "refusal" and rec["output"] is None
    assert exc.value.record == rec


def test_max_tokens_raises_without_reading_content(tmp_path):
    response = SimpleNamespace(
        id="msg_m",
        model="claude-opus-5-5",
        stop_reason="max_tokens",
        stop_details=None,
        usage=SimpleNamespace(input_tokens=50, output_tokens=16000, iterations=None),
        content=ExplodingContent(),
    )
    ai, _, log = _client(tmp_path, response)
    with pytest.raises(AITruncated, match="max_tokens"):
        _call(ai)
    [rec] = _records(log)
    assert rec["stop_reason"] == "max_tokens" and rec["output"] is None
    assert rec["usage"]["output_tokens"] == 16000


def test_refusal_with_real_sdk_object(tmp_path):
    msg = _message(
        "refusal",
        content=[],
        stop_details={"type": "refusal", "category": "bio", "explanation": "declined"},
    )
    ai, _, log = _client(tmp_path, msg)
    with pytest.raises(AIRefusal):
        _call(ai)
    assert _records(log)[0]["stop_details"]["category"] == "bio"


def test_unknown_stop_reason_is_not_treated_as_an_answer(tmp_path):
    response = SimpleNamespace(
        id="m", model="claude-opus-5-5", stop_reason="something_new", stop_details=None,
        usage=None, content=ExplodingContent(),
    )
    ai, _, log = _client(tmp_path, response)
    with pytest.raises(AIUnexpectedStop):
        _call(ai)
    assert _records(log)[0]["output"] is None


def test_tool_use_is_returned_and_logged(tmp_path):
    msg = _message(
        "tool_use",
        content=[{"type": "tool_use", "id": "tu_1", "name": "walk_graph", "input": {"max_depth": 2}}],
    )
    ai, _, log = _client(tmp_path, msg)
    res = _call(ai, tools=[{"name": "walk_graph", "description": "x", "input_schema": {"type": "object"}}])
    assert [t.name for t in res.tool_uses] == ["walk_graph"]
    assert _records(log)[0]["output"]["tool_uses"] == [{"name": "walk_graph", "input": {"max_depth": 2}}]


def test_thinking_blocks_are_not_part_of_the_text(tmp_path):
    msg = _message(content=[{"type": "thinking", "thinking": "", "signature": "s"}, {"type": "text", "text": "ok"}])
    ai, _, _ = _client(tmp_path, msg)
    assert _call(ai).text == "ok"


def test_fallback_is_recorded_with_served_model(tmp_path):
    response = SimpleNamespace(
        id="m",
        model="claude-opus-4-8",
        stop_reason="end_turn",
        stop_details=None,
        usage=SimpleNamespace(input_tokens=1, output_tokens=1, iterations=[SimpleNamespace(type="fallback_message")]),
        content=[SimpleNamespace(type="text", text="answer")],
    )
    ai, _, log = _client(tmp_path, response)
    res = _call(ai)
    rec = _records(log)[0]
    assert rec["fallback_used"] is True
    assert rec["model_requested"] == "claude-opus-5-5"
    assert rec["model_served"] == res.model == "claude-opus-4-8"


def test_api_error_is_logged_then_raised(tmp_path):
    ai, _, log = _client(tmp_path, error=ConnectionError("network down"))
    with pytest.raises(ConnectionError):
        _call(ai)
    [rec] = _records(log)
    assert rec["error"] == {"type": "ConnectionError", "message": "network down"}
    assert "latency_ms" in rec and "output" not in rec


def test_every_call_appends_one_line(tmp_path):
    ai, _, log = _client(tmp_path, _message())
    for _ in range(3):
        _call(ai)
    assert len(_records(log)) == 3


def test_input_hash_is_stable_and_sensitive():
    a = {"model": "m", "messages": [{"role": "user", "content": "x"}], "max_tokens": 1}
    b = {"max_tokens": 1, "messages": [{"content": "x", "role": "user"}], "model": "m"}
    assert input_hash(a) == input_hash(b)
    assert input_hash(a) != input_hash({**a, "model": "n"})


def test_hash_covers_prompt_inputs_not_fallback_settings(tmp_path):
    ai, _, log = _client(tmp_path, _message())
    _call(ai)
    _call(ai, fallbacks=None)
    _call(ai, system="Another prompt.")
    h = [r["input_hash"] for r in _records(log)]
    assert h[0] == h[1] != h[2]


def test_run_id_from_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("PI_RUN_ID", "dagster-run-42")
    stub, _ = _stub(_message())
    assert AIClient(client=stub, log_path=tmp_path / "l.jsonl").run_id == "dagster-run-42"


def test_no_network_client_is_built_when_one_is_injected(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    ai, messages, _ = _client(tmp_path, _message())
    _call(ai)
    assert ai.client.beta.messages is messages  # the stub, not a real anthropic.Anthropic()
