"""Publish-time checks: licence allowlist (PLT-09), methods lint (PLT-10), column allowlist (PLT-11)."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pytest
import yaml
from pydantic import ValidationError

from pi_platform.contracts.check import check_contracts
from pi_platform.gates import check as gates
from pi_platform.methods import check as methods
from pi_platform.registry.licences import LicenceEntry, licence_problem, load_licences
from pi_platform.registry.loader import load_registry

GATES = {
    "data": {"status": "pass", "signed_by": "A"},
    "method": {"status": "pass", "domain_reviewer": "B"},
    "value": {"status": "pass"},
    "safety": {"status": "pass"},
    "sustainability": {"status": "pass"},
}


def _pack(root: Path, sources: list[str] | None) -> Path:
    pack = root / "demo"
    pack.mkdir(parents=True)
    doc = {"id": "demo", "question": "q", "users": ["a"], "gates": GATES}
    if sources is not None:
        doc["sources"] = sources
    (pack / "question.yaml").write_text(yaml.safe_dump(doc))
    return pack


def _allowlist(tmp_path: Path, monkeypatch, *entries: dict) -> None:
    path = tmp_path / "licences.yaml"
    path.write_text(yaml.safe_dump({"licences": list(entries)}))
    monkeypatch.setenv("PI_LICENCES", str(path))


@pytest.mark.parametrize(
    ("entry", "code", "message"),
    [
        ({"status": "allowed"}, 0, ""),
        ({"status": "permission_granted", "permission": "Email of 1 Jan 2027, archived"}, 0, ""),
        ({"status": "permission_pending"}, 1, "written permission is still pending"),
        (None, 1, "not on the allowlist"),
    ],
)
def test_release_needs_an_allowed_licence(tmp_path, monkeypatch, capsys, entry, code, message):
    licence = load_registry()["cct_wards_2026"].licence
    _allowlist(tmp_path, monkeypatch, *([{"licence": licence, **entry}] if entry else []))
    _pack(tmp_path / "domains", ["cct_wards_2026"])
    assert gates.run(require_pass=True, root=tmp_path / "domains") == code
    assert message in capsys.readouterr().out


@pytest.mark.parametrize(("sources", "message"), [(None, "lists no `sources`"), (["nope"], "not in the registry")])
def test_release_blocks_when_sources_are_not_named(tmp_path, capsys, sources, message):
    _pack(tmp_path, sources)
    assert gates.run(require_pass=True, root=tmp_path) == 1
    assert message in capsys.readouterr().out


def test_licences_do_not_block_the_ci_report(tmp_path):
    _pack(tmp_path, None)
    assert gates.run(require_pass=False, root=tmp_path) == 0


def test_permission_granted_needs_a_record():
    with pytest.raises(ValidationError):
        LicenceEntry(licence="x", status="permission_granted")


def test_every_registered_source_has_a_reviewed_licence():
    licences = load_licences()
    unlisted = [s.id for s in load_registry().values() if "allowlist" in (licence_problem(s, licences) or "")]
    assert unlisted == []


def test_methods_lint(tmp_path, capsys):
    pack = _pack(tmp_path, ["a_src", "b_src"])
    assert methods.run(tmp_path) == 0  # no methods.md yet: skipped
    assert "skip" in capsys.readouterr().out

    page = pack / "methods.md"
    page.write_text("# M\n\n## Source bias: `a_src`\n\nPeople report.\n\n## Source bias: b_src\n\n## Next\n\ntext\n")
    assert methods.run(tmp_path) == 1  # b_src has a heading but no text
    out = capsys.readouterr().out
    assert "Source bias: b_src" in out and "Source bias: a_src" not in out

    page.write_text("## Source bias: a_src\nPeople report.\n## Source bias: b_src\nOfficial record.\n")
    assert methods.run(tmp_path) == 0


def test_methods_lint_ignores_headings_inside_code_blocks():
    assert methods.bias_sections("```\n## Source bias: a_src\ntext\n```\n") == {}


def test_mart_with_an_undeclared_column_fails(tmp_path):
    contracts = tmp_path / "domains" / "demo" / "contracts"
    contracts.mkdir(parents=True)
    (contracts / "ind.v1.yaml").write_text(yaml.safe_dump({
        "name": "ind", "version": 1, "table": "marts.ind", "unit_of_analysis": "ward", "boundary_set": "cct_ward",
        "boundary_vintage": "2026", "period_grain": "month", "definition": "d", "confidence_field": "confidence",
        "licence": "CC BY 4.0", "columns": [{"name": "area", "type": "str"}, {"name": "confidence", "type": "str"}],
    }))
    db = tmp_path / "wh.duckdb"
    with duckdb.connect(str(db)) as con:
        con.execute("create schema marts")
        con.execute("create table marts.ind (area varchar, confidence varchar, _source_ids varchar[])")
    assert check_contracts(tmp_path / "domains", db).errors == []  # lineage columns are always allowed
    with duckdb.connect(str(db)) as con:
        con.execute("alter table marts.ind add column latitude double")
    errors = check_contracts(tmp_path / "domains", db).errors
    assert len(errors) == 1 and "undeclared column 'latitude'" in errors[0]
