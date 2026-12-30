"""Response shapes and sample files for the designed screens (PLT-25)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from pi_platform import cli
from pi_platform.web_check import SAMPLE_MARKER
from serving.api import models, screens

FIXTURES = Path(__file__).parents[1] / "apps/web/fixtures"
FILES = sorted(FIXTURES.glob("*.json"))
REQUIRED = {"sources", "dates", "coverage", "definitions", "limitations", "confidence"}


def _model(name):
    return getattr(screens, name, None) or getattr(models, name)


def _load(name):
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_every_sample_is_marked_and_fits_its_model(path):
    doc = json.loads(path.read_text(encoding="utf-8"))
    assert doc["sample"] == SAMPLE_MARKER
    _model(doc["model"]).model_validate(doc["data"])


def test_samples_match_the_generator():
    spec = importlib.util.spec_from_file_location("generate_samples", FIXTURES / "generate.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    wanted = {name: module.render(*parts) for name, parts in module.samples().items()}
    assert wanted == {p.stem: p.read_text(encoding="utf-8") for p in FILES}


@pytest.mark.parametrize("name", ["SeriesResponse", "ComparisonResponse", "AreaResponse", "ExplanationResponse"])
def test_findings_keep_their_required_fields(name):
    assert set(_model(name).model_json_schema()["required"]) >= REQUIRED


def test_hidden_provisional_and_missing_are_never_zero():
    months = [m for s in _load("series")["data"]["series"] for m in s["months"]]
    states = {m["reports"]["state"] for m in months}
    assert states == {"shown", "hidden", "missing"}
    assert any(m["reports"].get("provisional") for m in months)
    assert all("value" not in m["reports"] for m in months if m["reports"]["state"] != "shown")
    with pytest.raises(ValidationError):
        screens.Hidden(reason="x", value=0)
    with pytest.raises(ValidationError):
        screens.Missing()


def _point(**change):
    good = next(m for m in _load("series")["data"]["series"][0]["months"] if m["band"])
    return screens.MonthPoint.model_validate({**good, **change})


@pytest.mark.parametrize("change", [
    {"range": None},
    {"no_range_reason": "both"},
    {"reports": {"state": "shown", "value": 9, "provisional": True}},
    {"reports": {"state": "hidden", "reason": "fewer than 5 reports"}},
])  # fmt: skip
def test_a_month_cannot_be_flagged_without_a_fair_baseline(change):
    _point()
    with pytest.raises(ValidationError):
        _point(**change)


def test_wards_cannot_be_ranked():
    data = _load("comparison")["data"]
    assert len(data["wards"]) == 118
    data["wards"].sort(key=lambda w: w["ratio"].get("value", 0))
    with pytest.raises(ValidationError, match="ward number"):
        screens.ComparisonResponse.model_validate(data)


def test_a_production_build_with_sample_data_fails(tmp_path, capsys):
    assert cli.main(["web-check", str(tmp_path)]) == 2
    (tmp_path / "index.html").write_text("<p>real</p>")
    assert cli.main(["web-check", str(tmp_path)]) == 0
    (tmp_path / "data.js").write_text((FIXTURES / "proof.json").read_text())
    assert cli.main(["web-check", str(tmp_path)]) == 1
    assert "data.js" in capsys.readouterr().out
