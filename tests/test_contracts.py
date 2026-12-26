from __future__ import annotations

import copy
from pathlib import Path
from types import SimpleNamespace

import duckdb
import pytest
import yaml

from pi_platform import cli
from pi_platform.contracts import check as contract_check
from pi_platform.contracts.check import check_contracts, check_published_immutability
from pi_platform.contracts.schema import ContractSpec, validate_contract_yaml


def _valid_contract(**overrides) -> dict:
    base = {
        "name": "sample_indicator",
        "version": 1,
        "status": "published",
        "table": "marts.sample_indicator",
        "unit_of_analysis": "ward",
        "boundary_set": "cct_ward",
        "boundary_vintage": "2026",
        "period_grain": "month",
        "definition": "Count of verified records per ward per month.",
        "confidence_field": "confidence_band",
        "licence": "CC-BY-4.0",
        "columns": [
            {"name": "area_code", "type": "str", "nullable": False},
            {"name": "period", "type": "date", "nullable": False},
            {"name": "value", "type": "double", "nullable": True},
            {"name": "confidence_band", "type": "str", "nullable": False},
        ],
    }
    base.update(overrides)
    return base


def _write_contract(root: Path, product: str, filename: str, data: dict) -> Path:
    path = root / product / "contracts" / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    return path


def _make_warehouse(path: Path, ddl: str) -> Path:
    con = duckdb.connect(str(path))
    try:
        con.execute(ddl)
    finally:
        con.close()
    return path


def test_valid_contract_loads_and_matches_warehouse(tmp_path: Path):
    domains = tmp_path / "domains"
    _write_contract(domains, "demo", "sample_indicator.v1.yaml", _valid_contract())
    db = _make_warehouse(
        tmp_path / "warehouse.duckdb",
        """
        CREATE SCHEMA marts;
        CREATE TABLE marts.sample_indicator (
            area_code VARCHAR,
            period DATE,
            value DOUBLE,
            confidence_band VARCHAR
        );
        """,
    )
    res = check_contracts(domains_root=domains, warehouse=db, require_warehouse=True)
    assert res.errors == []
    assert res.checked == 1
    assert res.warehouse_checked is True


def test_filename_and_version_mismatch_fails(tmp_path: Path):
    domains = tmp_path / "domains"
    _write_contract(domains, "demo", "sample_indicator.v2.yaml", _valid_contract(version=1))
    res = check_contracts(domains_root=domains)
    assert len(res.errors) == 1
    assert "version" in res.errors[0]


def test_bad_filename_pattern_fails():
    with pytest.raises(ValueError, match="filename must match"):
        validate_contract_yaml("sample_indicator.yaml", yaml.safe_dump(_valid_contract()))


def test_unknown_licence_and_missing_confidence_field_fail():
    with pytest.raises(ValueError, match="licence"):
        ContractSpec.model_validate(_valid_contract(licence="unknown"))
    with pytest.raises(ValueError, match="confidence_field"):
        ContractSpec.model_validate(_valid_contract(confidence_field="not_in_cols"))


def test_duplicate_columns_fail():
    cols = [
        {"name": "area_code", "type": "str"},
        {"name": "area_code", "type": "str"},
        {"name": "confidence_band", "type": "str"},
    ]
    with pytest.raises(ValueError, match="duplicate column"):
        ContractSpec.model_validate(_valid_contract(columns=cols))


def test_missing_table_column_and_incompatible_type_detected(tmp_path: Path):
    domains = tmp_path / "domains"
    _write_contract(domains, "demo", "sample_indicator.v1.yaml", _valid_contract())
    db = _make_warehouse(
        tmp_path / "warehouse.duckdb",
        """
        CREATE SCHEMA marts;
        CREATE TABLE marts.sample_indicator (
            area_code VARCHAR,
            period VARCHAR,
            confidence_band VARCHAR
        );
        """,
    )
    res = check_contracts(domains_root=domains, warehouse=db, require_warehouse=True)
    assert any("missing from table" in e and "value" in e for e in res.errors)
    assert any("incompatible" in e and "period" in e for e in res.errors)

    missing_db = _make_warehouse(tmp_path / "empty.duckdb", "CREATE TABLE other (id INTEGER);")
    res_missing = check_contracts(domains_root=domains, warehouse=missing_db, require_warehouse=True)
    assert any("not found in warehouse" in e for e in res_missing.errors)


def test_changing_published_contract_columns_fails_and_new_version_passes(tmp_path: Path):
    base_spec = ContractSpec.model_validate(_valid_contract())
    modified_data = _valid_contract()
    modified_data["columns"] = modified_data["columns"] + [{"name": "extra_col", "type": "int"}]
    modified_spec = ContractSpec.model_validate(modified_data)

    errors = check_published_immutability(
        {"demo/sample_indicator.v1.yaml": modified_spec},
        {"demo/sample_indicator.v1.yaml": base_spec},
    )
    assert len(errors) == 1
    assert "sample_indicator.v2.yaml" in errors[0]

    v2_data = _valid_contract(version=2)
    v2_data["columns"] = v2_data["columns"] + [{"name": "extra_col", "type": "int"}]
    v2_spec = ContractSpec.model_validate(v2_data)
    ok_errors = check_published_immutability(
        {"demo/sample_indicator.v1.yaml": base_spec, "demo/sample_indicator.v2.yaml": v2_spec},
        {"demo/sample_indicator.v1.yaml": base_spec},
    )
    assert ok_errors == []


def test_published_contract_cannot_move_back_to_draft():
    base_spec = ContractSpec.model_validate(_valid_contract())
    draft_spec = ContractSpec.model_validate(_valid_contract(status="draft"))

    errors = check_published_immutability(
        {"demo/sample_indicator.v1.yaml": draft_spec},
        {"demo/sample_indicator.v1.yaml": base_spec},
    )

    assert len(errors) == 1
    assert "status" in errors[0]
    assert "draft" in errors[0]
    assert "deprecated" in errors[0]


def test_published_contract_may_move_to_deprecated_unchanged():
    base_spec = ContractSpec.model_validate(_valid_contract())
    deprecated_spec = ContractSpec.model_validate(_valid_contract(status="deprecated"))

    errors = check_published_immutability(
        {"demo/sample_indicator.v1.yaml": deprecated_spec},
        {"demo/sample_indicator.v1.yaml": base_spec},
    )

    assert errors == []


@pytest.mark.parametrize(
    ("field_name", "override"),
    [
        ("table", {"table": "marts.other_indicator"}),
        ("unit_of_analysis", {"unit_of_analysis": "suburb"}),
        ("boundary_set", {"boundary_set": "other_boundary"}),
        ("boundary_vintage", {"boundary_vintage": "2027"}),
        ("period_grain", {"period_grain": "quarter"}),
        ("definition", {"definition": "A different definition."}),
        ("confidence_field", {"confidence_field": "area_code"}),
        ("licence", {"licence": "CC0-1.0"}),
    ],
)
def test_changing_any_published_contract_field_fails(field_name, override):
    base_spec = ContractSpec.model_validate(_valid_contract())
    changed_spec = ContractSpec.model_validate(_valid_contract(**override))

    errors = check_published_immutability(
        {"demo/sample_indicator.v1.yaml": changed_spec},
        {"demo/sample_indicator.v1.yaml": base_spec},
    )

    assert len(errors) == 1
    assert field_name in errors[0]
    assert "sample_indicator.v2.yaml" in errors[0]


def test_changing_published_column_nullability_or_description_fails():
    base_spec = ContractSpec.model_validate(_valid_contract())

    nullable_data = copy.deepcopy(_valid_contract())
    nullable_data["columns"][0]["nullable"] = True
    nullable_spec = ContractSpec.model_validate(nullable_data)
    nullable_errors = check_published_immutability(
        {"demo/sample_indicator.v1.yaml": nullable_spec},
        {"demo/sample_indicator.v1.yaml": base_spec},
    )
    assert len(nullable_errors) == 1
    assert "columns" in nullable_errors[0]

    description_data = copy.deepcopy(_valid_contract())
    description_data["columns"][0]["description"] = "Ward code."
    description_spec = ContractSpec.model_validate(description_data)
    description_errors = check_published_immutability(
        {"demo/sample_indicator.v1.yaml": description_spec},
        {"demo/sample_indicator.v1.yaml": base_spec},
    )
    assert len(description_errors) == 1
    assert "columns" in description_errors[0]


def test_deprecating_with_other_changes_still_fails():
    base_spec = ContractSpec.model_validate(_valid_contract())
    changed_spec = ContractSpec.model_validate(
        _valid_contract(status="deprecated", definition="A different definition.")
    )

    errors = check_published_immutability(
        {"demo/sample_indicator.v1.yaml": changed_spec},
        {"demo/sample_indicator.v1.yaml": base_spec},
    )

    assert len(errors) == 1
    assert "definition" in errors[0]


def test_unreadable_explicit_base_ref_fails_instead_of_skipping(tmp_path: Path):
    domains = tmp_path / "domains"
    _write_contract(domains, "demo", "sample_indicator.v1.yaml", _valid_contract())

    res = check_contracts(
        domains_root=domains,
        warehouse=tmp_path / "missing.duckdb",
        base_ref="no_such_ref_for_contract_check",
    )

    assert res.immutability_checked is False
    assert len(res.errors) == 1
    assert "no_such_ref_for_contract_check" in res.errors[0]
    assert "immutability check cannot run" in res.errors[0]


def test_invalid_baseline_contract_is_reported_and_others_still_checked(tmp_path: Path, monkeypatch):
    domains = tmp_path / "domains"
    changed = _valid_contract(definition="A different definition.")
    _write_contract(domains, "demo", "sample_indicator.v1.yaml", changed)

    baseline_paths = (
        "domains/demo/contracts/broken_indicator.v1.yaml\n"
        "domains/demo/contracts/sample_indicator.v1.yaml\n"
    )
    baseline_text = {
        "domains/demo/contracts/broken_indicator.v1.yaml": yaml.safe_dump(
            _valid_contract(name="broken_indicator", licence="unknown"),
            sort_keys=False,
        ),
        "domains/demo/contracts/sample_indicator.v1.yaml": yaml.safe_dump(
            _valid_contract(),
            sort_keys=False,
        ),
    }

    def fake_run(args, **kwargs):
        if args[1] == "ls-tree":
            return SimpleNamespace(returncode=0, stdout=baseline_paths, stderr="")
        rel = args[2].split(":", 1)[1]
        return SimpleNamespace(returncode=0, stdout=baseline_text[rel], stderr="")

    monkeypatch.setattr(contract_check, "subprocess", SimpleNamespace(run=fake_run))

    res = check_contracts(
        domains_root=domains,
        warehouse=tmp_path / "missing.duckdb",
        base_ref="origin/main",
    )

    assert res.immutability_checked is True
    assert any("broken_indicator.v1.yaml" in e and "invalid baseline contract" in e for e in res.errors)
    assert any("sample_indicator.v1.yaml" in e and "definition" in e for e in res.errors)
    # An invalid baseline file fails the run, so the message must not claim it is skipped.
    assert not any("skipping" in e for e in res.errors)


def test_invalid_baseline_dir_contract_is_reported_and_others_still_checked(tmp_path: Path):
    domains = tmp_path / "domains"
    changed = _valid_contract(definition="A different definition.")
    _write_contract(domains, "demo", "sample_indicator.v1.yaml", changed)

    baseline = tmp_path / "baseline"
    broken = _valid_contract(name="broken_indicator", licence="unknown")
    _write_contract(baseline, "demo", "broken_indicator.v1.yaml", broken)
    _write_contract(baseline, "demo", "sample_indicator.v1.yaml", _valid_contract())

    res = check_contracts(
        domains_root=domains,
        warehouse=tmp_path / "missing.duckdb",
        baseline_dir=baseline,
    )

    assert res.immutability_checked is True
    assert any("broken_indicator.v1.yaml" in e and "invalid baseline contract" in e for e in res.errors)
    assert any("sample_indicator.v1.yaml" in e and "definition" in e for e in res.errors)
    assert not any("skipping" in e for e in res.errors)


def test_cli_contract_check_runs_cleanly_on_repo(tmp_path: Path, monkeypatch, capsys):
    domains = tmp_path / "domains"
    _write_contract(domains, "demo", "sample_indicator.v1.yaml", _valid_contract())
    missing_warehouse = tmp_path / "missing.duckdb"
    monkeypatch.setenv("PI_DOMAINS_DIR", str(domains))
    monkeypatch.setenv("PI_WAREHOUSE", str(missing_warehouse))

    rc = cli.main(["contract-check", "--warehouse", str(missing_warehouse)])

    assert rc == 0
    assert "ok" in capsys.readouterr().out
