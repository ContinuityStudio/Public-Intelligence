from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from pi_platform.gates import check
from pi_platform.registry.loader import load_registry
from pi_platform.registry.schema import SourceSpec


def test_registry_loads_real_entries():
    reg = load_registry()
    assert {"cct_service_requests", "cct_wards_2026"} <= set(reg)


def test_unknown_licence_is_rejected():
    spec = load_registry()["cct_wards_2026"].model_dump()
    spec["licence"] = "unknown"
    with pytest.raises(ValidationError):
        SourceSpec.model_validate(spec)


def test_gates_report_real_question_file():
    assert check.run(require_pass=False) == 0
    assert check.run(require_pass=True) == 1  # all gates still pending: release is blocked


def test_gates_flag_bad_file(tmp_path: Path):
    d = tmp_path / "x"
    d.mkdir()
    (d / "question.yaml").write_text(
        "id: x\nquestion: q\nusers: [a]\ngates:\n  data: {status: pass}\n  method: {status: maybe}\n"
    )
    r = check.check_file(d / "question.yaml")
    assert any("signed_by" in e for e in r.errors)
    assert any("invalid status" in e for e in r.errors)
    assert any("value" in e for e in r.errors)
