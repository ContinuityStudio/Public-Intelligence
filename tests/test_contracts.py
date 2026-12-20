from __future__ import annotations

from pathlib import Path

import duckdb
import pytest
import yaml

from pi_platform import cli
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


def test_cli_contract_check_runs_cleanly_on_repo(capsys):
    rc = cli.main(["contract-check"])
    assert rc == 0
    assert "ok" in capsys.readouterr().out
