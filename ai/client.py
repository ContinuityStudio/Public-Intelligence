"""One wrapper for every Claude API call (02-ai-integration.md §4).

Each call writes one JSON line to the call log: run ID, touchpoint, prompt ID and
version, requested and served model, input hash, output, token usage, latency, stop
reason and request ID. The log is part of the audit trail, so a call is logged even
when it fails.

The stop reason is checked before content is read. A refusal or a max-tokens stop
raises instead of handing back empty or cut-off text as if it were an answer.

Refusal fallbacks are on by default (`fallbacks="default"`): if a safety classifier
declines, the API re-runs the request on a fallback model inside the same call. The
log records the model that actually served the answer and whether a fallback ran.
Pass `fallbacks=None` to turn this off for a route.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pi_platform.config import ai_log_path

DEFAULT_MODEL = "claude-opus-5-5"
FALLBACK_BETA = "server-side-fallback-2026-07-01"
ANSWER_STOPS = {"end_turn", "stop_sequence"}
CONTINUE_STOPS = {"tool_use", "pause_turn"}


class AIStopError(RuntimeError):
    """The model stopped without a usable answer. `record` is the logged call."""

    def __init__(self, message: str, record: dict[str, Any]):
        super().__init__(message)
        self.record = record


class AIRefusal(AIStopError):
    pass


class AITruncated(AIStopError):
    pass


class AIUnexpectedStop(AIStopError):
    pass


@dataclass
class AIResult:
    text: str
    content: list[Any]
    stop_reason: str
    model: str
    record: dict[str, Any] = field(repr=False)

    @property
    def tool_uses(self) -> list[Any]:
        return [b for b in self.content if getattr(b, "type", None) == "tool_use"]


def input_hash(payload: dict[str, Any]) -> str:
    """sha256 of the request inputs in canonical JSON, so identical inputs hash the same."""
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=_jsonable)
    return "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _jsonable(obj: Any) -> Any:
    for attr in ("model_dump", "to_dict"):
        fn = getattr(obj, attr, None)
        if callable(fn):
            return fn()
    return str(obj)


def _usage(usage: Any) -> dict[str, Any]:
    if usage is None:
        return {}
    keys = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
    return {k: getattr(usage, k, None) for k in keys}


def _fallback_ran(response: Any) -> bool:
    if any(getattr(b, "type", None) == "fallback" for b in getattr(response, "content", None) or []):
        return True
    iterations = getattr(getattr(response, "usage", None), "iterations", None) or []
    return any(getattr(i, "type", None) == "fallback_message" for i in iterations)


def _output(content: list[Any]) -> dict[str, Any]:
    text = "".join(getattr(b, "text", "") for b in content if getattr(b, "type", None) == "text")
    tools = [
        {"name": getattr(b, "name", None), "input": getattr(b, "input", None)}
        for b in content
        if getattr(b, "type", None) == "tool_use"
    ]
    return {"text": text, "tool_uses": tools}


class AIClient:
    def __init__(
        self,
        client: Any | None = None,
        log_path: Path | None = None,
        run_id: str | None = None,
        model: str = DEFAULT_MODEL,
    ):
        self._client = client
        self.log_path = Path(log_path) if log_path else ai_log_path()
        self.run_id = run_id or os.environ.get("PI_RUN_ID") or str(uuid.uuid4())
        self.model = model

    @property
    def client(self) -> Any:
        if self._client is None:
            import anthropic  # imported lazily so tests and CI never need credentials

            self._client = anthropic.Anthropic()
        return self._client

    def _write(self, record: dict[str, Any]) -> None:
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False, default=_jsonable) + "\n")

    def call(
        self,
        *,
        touchpoint: str,
        prompt_id: str,
        prompt_version: str,
        messages: list[dict[str, Any]],
        system: str | list[dict[str, Any]] | None = None,
        max_tokens: int = 16000,
        effort: str | None = None,
        output_format: dict[str, Any] | None = None,
        tools: list[dict[str, Any]] | None = None,
        model: str | None = None,
        fallbacks: str | list[dict[str, Any]] | None = "default",
    ) -> AIResult:
        model = model or self.model
        output_config: dict[str, Any] = {}
        if effort:
            output_config["effort"] = effort
        if output_format:
            output_config["format"] = output_format

        params: dict[str, Any] = {"model": model, "max_tokens": max_tokens, "messages": messages}
        if system is not None:
            params["system"] = system
        if output_config:
            params["output_config"] = output_config
        if tools:
            params["tools"] = tools

        record: dict[str, Any] = {
            "ts": datetime.now(UTC).isoformat(),
            "run_id": self.run_id,
            "touchpoint": touchpoint,
            "prompt_id": prompt_id,
            "prompt_version": prompt_version,
            "model_requested": model,
            "input_hash": input_hash(params),
        }

        if fallbacks is not None:
            params["betas"] = [FALLBACK_BETA]
            params["fallbacks"] = fallbacks

        start = time.perf_counter()
        try:
            response = self.client.beta.messages.create(**params)
        except Exception as exc:
            record.update(
                latency_ms=round((time.perf_counter() - start) * 1000),
                error={"type": type(exc).__name__, "message": str(exc)},
            )
            self._write(record)
            raise
        record["latency_ms"] = round((time.perf_counter() - start) * 1000)

        stop_reason = getattr(response, "stop_reason", None)
        stop_details = getattr(response, "stop_details", None)
        record.update(
            model_served=getattr(response, "model", None),
            fallback_used=_fallback_ran(response),
            request_id=getattr(response, "_request_id", None) or getattr(response, "id", None),
            stop_reason=stop_reason,
            stop_details=_jsonable(stop_details) if stop_details is not None else None,
            usage=_usage(getattr(response, "usage", None)),
        )

        # Decide from the stop reason before touching content.
        if stop_reason == "refusal":
            record["output"] = None
            self._write(record)
            category = getattr(stop_details, "category", None)
            raise AIRefusal(f"{touchpoint}/{prompt_id}: model declined (category={category})", record)
        if stop_reason == "max_tokens":
            record["output"] = None
            self._write(record)
            raise AITruncated(f"{touchpoint}/{prompt_id}: hit max_tokens={max_tokens}; output is incomplete", record)
        if stop_reason not in ANSWER_STOPS | CONTINUE_STOPS:
            record["output"] = None
            self._write(record)
            raise AIUnexpectedStop(f"{touchpoint}/{prompt_id}: unexpected stop_reason {stop_reason!r}", record)

        content = list(getattr(response, "content", None) or [])
        out = _output(content)
        record["output"] = out
        self._write(record)
        return AIResult(
            text=out["text"],
            content=content,
            stop_reason=stop_reason,
            model=record["model_served"],
            record=record,
        )
