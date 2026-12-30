"""Claims store (PLT-05): every rule in 03 §1 and §6."""

from __future__ import annotations

import duckdb
import pytest
from pydantic import ValidationError

from pi_platform.claims.store import (
    ClaimError,
    Evidence,
    NewClaim,
    add_claim,
    check_store,
    create_schema,
    derive_epistemic,
    get_claims,
    supersede_claim,
)

REG = {"src_a", "src_b"}


@pytest.fixture
def con():
    with duckdb.connect() as c:
        create_schema(c)
        create_schema(c)  # safe to run twice
        yield c


def _claim(**over) -> NewClaim:
    base = {
        "domain": "demo", "release_tag": "v1", "level": "observation", "confidence": "medium",
        "statement": "Ward {ward} logged {n} reports.", "values": {"ward": "010", "n": 12},
        "limitations": ["Reports are not outages."], "author_type": "machine",
        "evidence": [Evidence(evidence_kind="reported", source_ids=["src_a"], mart_table="m.x",
                              mart_row_keys={"ward": "010"}, transform_run_id="r1")],
    }
    return NewClaim(**{**base, **over})


def _kinds(*kinds: str) -> list[Evidence]:
    return [Evidence(evidence_kind=k, source_ids=["src_a"]) for k in kinds]


def test_claim_round_trips_with_evidence(con):
    cid = add_claim(con, _claim(geography={"ward": "010"}), REG)
    (c,) = get_claims(con)
    assert (c["claim_id"], c["text"], c["epistemic"]) == (cid, "Ward 010 logged 12 reports.", "reported")
    assert c["evidence"][0]["mart_row_keys"] == {"ward": "010"} and c["geography"] == {"ward": "010"}
    assert check_store(con, REG) == []


def test_every_claim_needs_evidence(con):
    with pytest.raises(ClaimError, match="at least one evidence"):
        add_claim(con, _claim(evidence=[]), REG)


def test_evidence_must_be_a_registered_source(con):
    bad = [Evidence(evidence_kind="reported", source_ids=["src_a", "found_online"])]
    with pytest.raises(ClaimError, match="found_online"):
        add_claim(con, _claim(evidence=bad), REG)


def test_association_needs_two_different_observations(con):
    a, b = add_claim(con, _claim(), REG), add_claim(con, _claim(), REG)
    for deps in ([], [a], [a, a]):
        with pytest.raises(ClaimError, match="at least 2 observations"):
            add_claim(con, _claim(level="association", depends_on=deps), REG)
    assoc = add_claim(con, _claim(level="association", depends_on=[a, b]), REG)
    with pytest.raises(ClaimError, match="at least 2 observations"):  # an association is not an observation
        add_claim(con, _claim(level="association", depends_on=[a, assoc]), REG)
    with pytest.raises(ClaimError, match="do not exist"):
        add_claim(con, _claim(depends_on=[999]), REG)


def test_explanation_cannot_be_machine_authored(con):
    with pytest.raises(ClaimError, match="cannot be machine-authored"):
        add_claim(con, _claim(level="explanation"), REG)
    with pytest.raises(ClaimError, match="reviewed_by"):
        add_claim(con, _claim(level="explanation", author_type="machine_reviewed"), REG)
    add_claim(con, _claim(level="explanation", author_type="machine_reviewed", reviewed_by="A. Reviewer"), REG)
    add_claim(con, _claim(level="explanation", author_type="analyst"), REG)


@pytest.mark.parametrize(
    ("kinds", "expected"),
    [
        (["verified_record"], "known"),
        (["verified_record", "reported"], "reported"),
        (["reported", "estimate"], "estimated"),
        (["verified_record", "inference"], "estimated"),
    ],
)
def test_epistemic_status_follows_the_weakest_evidence(con, kinds, expected):
    assert derive_epistemic(kinds) == expected
    add_claim(con, _claim(evidence=_kinds(*kinds)), REG)
    assert get_claims(con)[0]["epistemic"] == expected
    wrong = "known" if expected != "known" else "reported"
    with pytest.raises(ClaimError, match=f"makes it '{expected}'"):
        add_claim(con, _claim(evidence=_kinds(*kinds), epistemic=wrong), REG)


def test_check_store_finds_a_stored_status_that_does_not_match(con):
    add_claim(con, _claim(), REG)
    con.execute("insert into claims.claim_evidence values (1, 'estimate', null, null, ['src_a'], null, null)")
    assert check_store(con, REG) == ["claim 1: epistemic is 'reported' but its evidence makes it 'estimated'"]


def test_correction_adds_a_claim_and_never_changes_the_old_one(con):
    old = add_claim(con, _claim(), REG)
    before = con.execute("select * from claims.claim where claim_id = ?", [old]).fetchall()
    new = supersede_claim(con, old, _claim(values={"ward": "010", "n": 13}), REG, "One report was missing.")
    assert con.execute("select * from claims.claim where claim_id = ?", [old]).fetchall() == before
    assert [c["claim_id"] for c in get_claims(con)] == [new]
    history = get_claims(con, include_superseded=True)
    assert [(c["claim_id"], c["superseded_by"]) for c in history] == [(old, new), (new, None)]
    with pytest.raises(ClaimError, match="already superseded"):
        supersede_claim(con, old, _claim(), REG, "x")
    with pytest.raises(ClaimError, match="does not exist"):
        supersede_claim(con, 999, _claim(), REG, "x")


def test_a_correction_needs_a_reason_that_readers_see(con):
    old = add_claim(con, _claim(), REG)
    with pytest.raises(ClaimError, match="needs a reason"):
        supersede_claim(con, old, _claim(), REG, "  ")
    with pytest.raises(ClaimError, match="only a correction"):
        add_claim(con, _claim(), REG, reason="x")
    new = supersede_claim(con, old, _claim(), REG, "One report was missing.")
    assert [c["change_reason"] for c in get_claims(con, claim_ids=[new])] == ["One report was missing."]


def test_failed_write_leaves_nothing_behind(con):
    with pytest.raises(duckdb.ConstraintException):
        add_claim(con, _claim(), REG, supersedes=999, reason="x")
    assert con.execute("select count(*) from claims.claim").fetchone()[0] == 0
    add_claim(con, _claim(), REG)


@pytest.mark.parametrize(
    "over",
    [{"values": {"ward": "010"}}, {"values": {"ward": "010", "n": 1, "x": 2}}, {"statement": "{"}, {"limitations": []}],
)
def test_malformed_claims_are_rejected(over):
    with pytest.raises(ValidationError):
        _claim(**over)
