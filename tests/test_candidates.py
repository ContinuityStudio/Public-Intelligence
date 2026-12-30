"""Candidate source store and `pi candidates` (PLT-21)."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pytest
import yaml

from pi_platform import cli
from pi_platform.candidates import store
from pi_platform.registry.loader import load_registry

URL = "https://www.example.org/notices/water"


@pytest.fixture
def con(zones):
    with duckdb.connect(str(zones["warehouse"])) as c:
        store.create_schema(c)
        yield c


def _add(con, url=URL, **kw):
    return store.add_candidate(con, url, b"<p>Notice</p>", "water in Khayelitsha", resolved_topic="water", **kw)


def _history(con, cid):
    return con.execute(
        "select old_status, new_status, reason from candidates.candidate_status_history where candidate_id = ?", [cid]
    ).fetchall()


def test_add_writes_a_snapshot_with_the_raw_zone_writer(con, zones):
    c = store.get_candidate(con, _add(con))
    assert (c["status"], c["request_count"], c["licence"]) == ("candidate", 1, None)
    path = Path(c["snapshot_path"])
    assert path.read_bytes() == b"<p>Notice</p>" and path.stem == c["snapshot_sha256"]
    assert zones["raw"] in path.parents and (path.parent / "manifest.json").is_file()


def test_repeat_request_raises_the_count_and_keeps_the_query(con):
    a = _add(con)
    assert _add(con, url="HTTPS://WWW.example.org/notices/water#top") == a
    other = _add(con, url="https://www.example.org/other")
    assert store.get_candidate(con, a)["request_count"] == 2
    assert con.execute("select count(*) from candidates.candidate_query where candidate_id = ?", [a]).fetchone()[0] == 2
    assert [c["candidate_id"] for c in store.list_candidates(con)] == [a, other]  # most requested first


@pytest.mark.parametrize("url", ["ftp://example.org/x", "javascript:alert(1)", "example.org", "https://u:p@example.org"])
def test_only_plain_web_addresses_are_stored(con, url):
    with pytest.raises(store.CandidateError):
        _add(con, url=url)


def test_reject_needs_a_reason_and_the_reason_is_kept(con):
    cid = _add(con)
    with pytest.raises(store.CandidateError, match="needs a reason"):
        store.reject(con, cid, "rev", "  ")
    store.reject(con, cid, "rev", "Copies another site")
    _add(con)  # found again: stays rejected
    c = store.get_candidate(con, cid)
    assert (c["status"], c["status_reason"], c["request_count"]) == ("rejected", "Copies another site", 2)
    store.start_review(con, cid, "rev")  # comes back only through review, and the history keeps the reason
    assert _history(con, cid) == [
        (None, "candidate", None), ("candidate", "rejected", "Copies another site"), ("rejected", "in_review", None),
    ]


def test_promote_writes_a_draft_and_marks_the_candidate_verified(con, tmp_path):
    cid, drafts = _add(con), tmp_path / "drafts"
    with pytest.raises(store.CandidateError, match="only 'in_review'"):
        store.promote(con, cid, "rev", "city_notices", drafts, publisher="City", licence="CC BY 4.0")
    store.start_review(con, cid, "rev")
    with pytest.raises(store.CandidateError, match="licence must be known"):
        store.promote(con, cid, "rev", "city_notices", drafts, publisher="City")
    assert not drafts.exists() and store.get_candidate(con, cid)["status"] == "in_review"

    path = store.promote(con, cid, "rev", "city_notices", drafts, publisher="City", licence="CC BY 4.0")
    draft = yaml.safe_load(path.read_text())
    assert (draft["id"], draft["endpoint"], draft["licence"]) == ("city_notices", URL, "CC BY 4.0")
    c = store.get_candidate(con, cid)
    assert (c["status"], c["registry_id"], c["reviewed_by"]) == ("verified", "city_notices", "rev")


def test_an_unfinished_draft_is_not_a_valid_registry_entry(con, tmp_path):
    cid = _add(con)
    store.start_review(con, cid, "rev")
    store.promote(con, cid, "rev", "city_notices", tmp_path / "d", publisher="City", licence="CC BY 4.0")
    with pytest.raises(ValueError):
        load_registry(tmp_path / "d")


def test_cli(zones, monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("PI_REGISTRY_DRAFTS_DIR", str(tmp_path / "drafts"))
    assert cli.main(["candidates", "list"]) == 2  # no warehouse: nothing is created
    assert not zones["warehouse"].exists()
    with duckdb.connect(str(zones["warehouse"])) as c:
        store.create_schema(c)
        cid = str(_add(c))
    assert cli.main(["candidates", "list"]) == 0
    assert URL in capsys.readouterr().out
    assert cli.main(["candidates", "review", cid, "--reviewer", "rev"]) == 0
    with pytest.raises(SystemExit):
        cli.main(["candidates", "reject", cid, "--reviewer", "rev"])  # no --reason
    assert cli.main(["candidates", "promote", cid, "--reviewer", "rev", "--registry-id", "city_notices",
                     "--publisher", "City", "--licence", "CC BY 4.0"]) == 0
    assert (tmp_path / "drafts" / "city_notices.yaml").is_file()
    assert cli.main(["candidates", "reject", cid, "--reviewer", "rev", "--reason", "x"]) == 2
