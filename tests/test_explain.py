"""Fixed checks for an unusual change (INF-19), on made-up cities with a known answer."""

from __future__ import annotations

import re
from datetime import date

import duckdb
import numpy as np
import pandas as pd
import pytest
import yaml
from conftest import busy_city
from fastapi.testclient import TestClient

from pi_platform.config import domains_dir
from pi_platform.stats.expected_range import Rule, expected_table
from pi_platform.stats.explain import CHECKS, Thresholds, along_with, explain
from pi_platform.stats.signals import standing_out
from serving.api.app import create_app

RULE = Rule(level=0.99, window_months=24, min_history_months=24, min_expected=5)
LIMITS = Thresholds(supported_at=0.5, not_supported_at=0.2, min_change=10)
MONTHS = pd.date_range("2023-01-01", periods=45, freq="MS")
LAST = [40, 41]  # May and June 2026, the last settled months
SETTLED = 42
WARDS = ["001", "002", "003", "004", "005"]
SPEC = yaml.safe_load((domains_dir() / "infrastructure" / "question.yaml").read_text())["explanations"]
CAUSE = re.compile(r"\b(because|caus\w*|due to|led to|leads to|result\w*|reason\w*|explain\w*|blame\w*|therefore|why|"
                   r"responsible|fault of|thanks to)\b", re.IGNORECASE)


def _monthly(wards: dict[str, np.ndarray], **extra) -> pd.DataFrame:
    return pd.DataFrame([
        {"ward_2026": w, "month": m, "measure_group": "network_leak", "reports": float(n), "suppressed": False,
         "is_provisional": t >= SETTLED, **{k: v[t] if w == "001" else v[0] for k, v in extra.items()}}
        for w, series in wards.items() for t, (m, n) in enumerate(zip(MONTHS, series, strict=True)) if n > 0])


def _verdicts(leaks: dict | None = None, others: dict | None = None, repeats=None, cells=None) -> pd.Series:
    """Ward 001 has three times its usual leaks in the last two settled months. Everything else is flat."""
    flat, up = np.full(45, 40.0), np.full(45, 40.0)
    up[LAST] = 120
    reports = _monthly({**dict.fromkeys(WARDS, flat), "001": up, "unknown": np.full(45, 20.0), **(leaks or {})},
                       repeat_share=np.full(45, 0.1) if repeats is None else repeats)
    intensity = _monthly({**dict.fromkeys(WARDS, np.full(45, 100.0)), **(others or {})})
    expected = expected_table(reports, RULE, 5)
    signals = standing_out(expected, 2)
    areas = pd.DataFrame(
        [{"h3_r8": c, "period_start": pd.Timestamp(p), "measure_group": "network_leak", "reports": n,
          "suppressed": n is None, "wards_2026": w}
         for p, by in (cells or {}).items() for c, (n, w) in by.items()],
        columns=["h3_r8", "period_start", "measure_group", "reports", "suppressed", "wards_2026"])
    out = explain(signals[signals["ward_2026"] == "001"], expected, reports, intensity, areas, RULE, LIMITS, 5,
                  ["municipal_spending"])
    assert list(out["check_id"]) == [*CHECKS, "municipal_spending"]
    return out.set_index("check_id")["verdict"]


def test_a_change_in_one_ward_only_fits_nothing_we_can_test():
    got = _verdicts()
    assert got["general_reporting"] == got["citywide"] == got["repeats"] == got["location_recording"] == "not_supported"
    assert got["one_small_area"] == "cannot_tell"  # no small-area counts for these months
    assert got["municipal_spending"] == "missing"


def test_more_reporting_in_general():
    more = np.full(45, 100.0)
    more[LAST] = 280
    assert _verdicts(others={"001": more})["general_reporting"] == "supported"
    more[LAST] = 140
    assert _verdicts(others={"001": more})["general_reporting"] == "cannot_tell"
    more[LAST] = 40  # the other way
    assert _verdicts(others={"001": more})["general_reporting"] == "not_supported"


def test_a_ward_with_few_other_requests_cannot_be_compared():
    assert _verdicts(others={"001": np.full(45, 2.0)})["general_reporting"] == "cannot_tell"


def test_a_rise_in_the_whole_city():
    up = np.full(45, 40.0)
    up[LAST] = 110
    assert _verdicts(leaks={w: up for w in WARDS})["citywide"] == "supported"


def test_many_reports_of_the_same_fault():
    share = np.full(45, 0.1)
    share[LAST] = 0.7
    assert _verdicts(repeats=share)["repeats"] == "supported"
    share[LAST] = 0.33
    assert _verdicts(repeats=share)["repeats"] == "cannot_tell"


@pytest.mark.parametrize("now, verdict", [
    ({"a": (150, "001"), "b": (20, "001"), "c": (22, "001,002")}, "supported"),
    ({c: (50 if c != "z" else 400, "001" if c != "z" else "002") for c in "abcdefz"}, "not_supported"),
    ({"a": (21, "001"), "b": (20, "001"), "c": (24, "001")}, "cannot_tell"),  # too small to split up
    ({"a": (None, "001"), "b": (20, "001"), "c": (80, "001,002")}, "supported"),  # a hidden cell counts as 2.5
])
def test_one_small_area(now, verdict):
    before = {c: (20, w) for c, (_, w) in now.items()}
    halves = {"2026-01-01": now, "2025-01-01": before}
    assert _verdicts(cells=halves)["one_small_area"] == verdict


def test_a_change_in_how_locations_are_recorded():
    """Every ward gets half its reports, because the rest now has no known ward."""
    known, unknown = np.full(45, 40.0), np.full(45, 20.0)
    known[LAST], unknown[LAST] = 16, 140
    mine = known.copy()
    mine[LAST] = 6
    assert _verdicts(leaks={**{w: known for w in WARDS}, "001": mine, "unknown": unknown})["location_recording"] \
        == "supported"


def test_thresholds():
    assert [LIMITS.verdict(x) for x in (0.5, 0.49, 0.21, 0.2, -1, None, float("nan"))] == [
        "supported", "cannot_tell", "cannot_tell", "not_supported", "not_supported", "cannot_tell", "cannot_tell"]
    assert along_with(3, 3).share == 1 and along_with(1 / 3, 1 / 3).share == pytest.approx(1)
    assert along_with(3, 1).share == 0 and along_with(1, 2).share is None
    with pytest.raises(ValueError):
        Thresholds(0.2, 0.5, 10)


def test_every_check_is_written_down_in_full():
    ids = [c["id"] for c in SPEC["checks"]]
    assert ids[:5] == list(CHECKS)
    for c in SPEC["checks"]:
        assert c["question"].endswith("?")
        if "needed" in c:
            assert c["needed"] and c["missing"]
        else:
            assert c["input"] and all(c[v].endswith(".") for v in ("supported", "not_supported", "cannot_tell"))
    assert set(SPEC["verdict_labels"]) == {"supported", "not_supported", "cannot_tell", "missing"}


def test_no_text_states_a_cause():
    texts = [str(v) for c in SPEC["checks"] for k, v in c.items() if k != "id"] + list(SPEC["verdict_labels"].values())
    assert not [t for t in texts if CAUSE.search(t)]
    assert CAUSE.search("Reports rose because pipes are old.")  # the test can fail


@pytest.fixture(scope="module")
def busy(fixture_warehouse, tmp_path_factory):
    path = fixture_warehouse.copy(tmp_path_factory.mktemp("explain") / "wh.duckdb")
    with duckdb.connect(str(path)) as con:
        busy_city(con)
    return path


def test_the_endpoint_shows_every_check_with_its_needed_record(busy):
    params = {"place_id": "cct:ward:2026:061", "measure_group": "supply_failure"}
    with TestClient(create_app(str(busy), preview=True)) as api:
        body = api.get("/explanations", params=params).json()
        assert [c["check_id"] for c in body["checks"]] == [c["id"] for c in SPEC["checks"]]
        assert body["reviewed_by"] is None and body["confidence"] == "low"
        assert body["measure"]["nature"] == "experimental" and "do not find causes" in body["limitations"][0]
        by_id = {c["check_id"]: c for c in body["checks"]}
        spending = by_id["municipal_spending"]
        assert spending["verdict"] == "missing" and "water projects" in spending["needed"]
        request = body["record_request"]
        assert request["reviewed"] is False and request["send_url"].startswith("https://www.capetown.gov.za/")
        assert "Ward 61 (2026 ward boundaries)" in request["text"] and "water projects" in request["text"]
        assert "{" not in request["text"] and not CAUSE.search(request["text"])
        for day in body["period"].values():
            assert f"{date.fromisoformat(day):%B %Y}" in request["text"]
        assert by_id["citywide"]["verdict"] != "missing" and len(by_id["citywide"]["other_line"]) == 24
        assert not any("{" in c["finding"] or CAUSE.search(c["finding"]) for c in body["checks"])
        for other in ({**params, "place_id": "cct:ward:2026:010"}, {**params, "measure_group": "x"},
                      {**params, "place_id": "cct:suburb:5558235"}):
            assert api.get("/explanations", params=other).status_code == 404
    with TestClient(create_app(str(busy), preview=False)) as public:
        assert public.get("/explanations", params=params).status_code == 404


def test_nothing_is_shown_in_public_before_a_person_approves(busy, tmp_path, monkeypatch):
    """Even when every gate has passed and every contract is published."""
    import shutil
    root = tmp_path / "domains"
    shutil.copytree(domains_dir(), root)
    for path in (root / "infrastructure" / "contracts").glob("*.yaml"):
        path.write_text(path.read_text().replace("status: draft", "status: published"))
    question = root / "infrastructure" / "question.yaml"
    monkeypatch.setenv("PI_DOMAINS_DIR", str(root))
    params = {"place_id": "cct:ward:2026:061", "measure_group": "supply_failure"}
    with TestClient(create_app(str(busy), preview=False)) as public:
        assert "approved by an expert" in public.get("/explanations", params=params).json()["detail"]
        question.write_text(question.read_text().replace('  reviewed_by: ""', '  reviewed_by: "A. Person"', 1))
        body = public.get("/explanations", params=params).json()
        assert body["reviewed_by"] and "A. Person" not in str(body)
        assert body["record_request"] is None  # its text needs a reviewer of its own
        text = question.read_text()
        head, tail = text.split("record_request:", 1)
        question.write_text(head + "record_request:" + tail.replace('reviewed_by: ""', 'reviewed_by: "B. Person"', 1))
        body = public.get("/explanations", params=params).json()
        assert body["record_request"]["reviewed"] and "B. Person" not in str(body)
