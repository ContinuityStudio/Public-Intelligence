"""Validate indicator contracts, DuckDB tables/columns, and published version immutability."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import duckdb

from pi_platform.config import domains_dir, warehouse_path
from pi_platform.contracts.schema import (
    ContractSpec,
    LogicalColumnType,
    discover_contract_paths,
    validate_contract_yaml,
)

# Maps logical contract column types to compatible DuckDB information_schema data types.
COMPATIBLE_DUCKDB_TYPES: dict[LogicalColumnType, set[str]] = {
    "str": {"VARCHAR", "CHAR", "TEXT", "STRING"},
    "int": {"TINYINT", "SMALLINT", "INTEGER", "INT", "INT4", "BIGINT", "INT8", "HUGEINT"},
    "bigint": {"BIGINT", "INT8", "HUGEINT"},
    "float": {"FLOAT", "REAL", "FLOAT4", "DOUBLE", "FLOAT8", "DECIMAL"},
    "double": {"DOUBLE", "FLOAT8", "DECIMAL", "FLOAT", "REAL"},
    "bool": {"BOOLEAN", "BOOL"},
    "date": {"DATE"},
    "timestamp": {
        "TIMESTAMP",
        "TIMESTAMP WITH TIME ZONE",
        "TIMESTAMPTZ",
        "TIMESTAMP_S",
        "TIMESTAMP_MS",
        "TIMESTAMP_NS",
    },
    "json": {"JSON", "VARCHAR"},
}


# Every mart row carries these (platform rule), so a contract does not declare them.
LINEAGE_COLUMNS = {"_source_ids", "_raw_paths", "_transform_run_id"}


@dataclass
class ContractCheckResult:
    checked: int = 0
    errors: list[str] = field(default_factory=list)
    warehouse_checked: bool = False
    immutability_checked: bool = False


def _normalize_duckdb_type(raw_type: str) -> str:
    upper = raw_type.strip().upper()
    if upper.startswith("DECIMAL"):
        return "DECIMAL"
    return upper


def _split_table_ref(table_ref: str) -> tuple[str | None, str]:
    if "." in table_ref:
        schema_name, table_name = table_ref.split(".", 1)
        return schema_name, table_name
    return None, table_ref


def _check_against_warehouse(contracts: dict[str, ContractSpec], db_path: Path) -> list[str]:
    errors: list[str] = []
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        rows = con.execute(
            """
            SELECT table_schema, table_name, column_name, data_type
            FROM information_schema.columns
            """
        ).fetchall()
    finally:
        con.close()

    by_qualified: dict[tuple[str, str], dict[str, str]] = {}
    by_name: dict[str, list[tuple[str, dict[str, str]]]] = {}
    for schema_name, table_name, col_name, data_type in rows:
        key = (schema_name.lower(), table_name.lower())
        cols = by_qualified.setdefault(key, {})
        cols[col_name.lower()] = _normalize_duckdb_type(data_type)
    for (schema_name, table_name), cols in by_qualified.items():
        by_name.setdefault(table_name, []).append((schema_name, cols))

    for key, spec in sorted(contracts.items()):
        schema_name, table_name = _split_table_ref(spec.table)
        if schema_name is not None:
            actual_cols = by_qualified.get((schema_name.lower(), table_name.lower()))
            if actual_cols is None:
                errors.append(f"{key}: table '{spec.table}' not found in warehouse {db_path.name}")
                continue
        else:
            matches = by_name.get(table_name.lower(), [])
            if not matches:
                errors.append(f"{key}: table '{spec.table}' not found in warehouse {db_path.name}")
                continue
            if len(matches) > 1:
                schemas = ", ".join(sorted(m[0] for m in matches))
                errors.append(f"{key}: table '{spec.table}' is ambiguous across schemas ({schemas}); qualify it")
                continue
            actual_cols = matches[0][1]

        for col in spec.columns:
            actual_type = actual_cols.get(col.name.lower())
            if actual_type is None:
                errors.append(f"{key}: column '{col.name}' missing from table '{spec.table}'")
                continue
            allowed = COMPATIBLE_DUCKDB_TYPES[col.type]
            if actual_type not in allowed:
                errors.append(
                    f"{key}: column '{col.name}' has DuckDB type '{actual_type}', "
                    f"incompatible with contract type '{col.type}'"
                )
        declared = {col.name.lower() for col in spec.columns} | LINEAGE_COLUMNS
        for extra in sorted(set(actual_cols) - declared):
            errors.append(f"{key}: table '{spec.table}' exposes undeclared column '{extra}'")
    return errors


def check_published_immutability(
    current: dict[str, ContractSpec],
    baseline: dict[str, ContractSpec],
) -> list[str]:
    """Fails if any previously published contract version changes in any way.

    The only permitted change is moving status from published to deprecated.
    Every other field, including column nullability and descriptions, must
    stay exactly as published.
    """
    errors: list[str] = []
    for key, old_spec in sorted(baseline.items()):
        if old_spec.status != "published":
            continue
        new_spec = current.get(key)
        if new_spec is None:
            errors.append(
                f"{key}: published contract v{old_spec.version} was removed; "
                f"keep published versions and add a new version instead"
            )
            continue
        if new_spec.status not in ("published", "deprecated"):
            errors.append(
                f"{key}: published contract v{old_spec.version} changed status "
                f"from 'published' to '{new_spec.status}'; a published version "
                f"may only stay published or move to deprecated"
            )
            continue
        old_dump = old_spec.model_dump()
        new_dump = new_spec.model_dump()
        old_dump.pop("status")
        new_dump.pop("status")
        if old_dump != new_dump:
            changed = sorted(
                field_name
                for field_name in old_dump
                if old_dump[field_name] != new_dump[field_name]
            )
            errors.append(
                f"{key}: published contract v{old_spec.version} changed "
                f"{', '.join(changed)}; breaking changes require a new version "
                f"file ({old_spec.name}.v{old_spec.version + 1}.yaml)"
            )
    return errors


def _load_contracts_from_git_ref(
    base_ref: str, repo_root: Path
) -> tuple[dict[str, ContractSpec] | None, list[str]]:
    """Loads baseline contracts from a git ref, collecting per file errors.

    Returns None for the contracts only when the baseline cannot be listed
    at all, which the caller must surface as an error because an explicit
    base ref was requested. A single unreadable or invalid baseline file is
    reported as an error, so the run fails, while the remaining baseline
    contracts still get checked instead of the whole run crashing.
    """
    ls = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", base_ref, "domains"],
        cwd=repo_root,
        text=True,
        encoding="utf-8",
        capture_output=True,
    )
    if ls.returncode != 0:
        detail = ls.stderr.strip() or f"git ls-tree exited with code {ls.returncode}"
        return None, [
            f"could not read baseline contracts from base ref '{base_ref}': {detail}; "
            f"the published contract immutability check cannot run"
        ]
    contracts: dict[str, ContractSpec] = {}
    errors: list[str] = []
    for rel in sorted(ls.stdout.splitlines()):
        parts = Path(rel).parts
        if len(parts) == 4 and parts[0] == "domains" and parts[2] == "contracts" and parts[3].endswith(".yaml"):
            key = f"{parts[1]}/{parts[3]}"
            show = subprocess.run(
                ["git", "show", f"{base_ref}:{rel}"],
                cwd=repo_root,
                text=True,
                encoding="utf-8",
                capture_output=True,
            )
            if show.returncode != 0:
                detail = show.stderr.strip() or f"git show exited with code {show.returncode}"
                errors.append(
                    f"{key}: could not read baseline contract from base ref "
                    f"'{base_ref}': {detail}"
                )
                continue
            try:
                contracts[key] = validate_contract_yaml(parts[3], show.stdout)
            except Exception as exc:
                errors.append(f"{key}: invalid baseline contract on base ref '{base_ref}': {exc}")
    return contracts, errors


def _load_contracts_collecting_errors(
    root: Path, *, baseline: bool = False
) -> tuple[dict[str, ContractSpec], list[str], int]:
    """Loads every contract under root, collecting per file errors.

    One invalid file is reported as an error, so the run fails, while the
    remaining contracts still load and get checked.
    """
    contracts: dict[str, ContractSpec] = {}
    errors: list[str] = []
    paths = discover_contract_paths(root)
    for path in paths:
        rel_key = f"{path.parent.parent.name}/{path.name}"
        try:
            contracts[rel_key] = validate_contract_yaml(path.name, path.read_text(encoding="utf-8"))
        except Exception as exc:
            label = "invalid baseline contract: " if baseline else ""
            errors.append(f"{rel_key}: {label}{exc}")
    return contracts, errors, len(paths)


def check_contracts(
    domains_root: Path | None = None,
    warehouse: Path | None = None,
    require_warehouse: bool = False,
    baseline_dir: Path | None = None,
    base_ref: str | None = None,
) -> ContractCheckResult:
    domains_root = domains_root or domains_dir()
    result = ContractCheckResult()

    contracts, errors, result.checked = _load_contracts_collecting_errors(domains_root)
    result.errors.extend(errors)
    if result.errors:
        return result

    if baseline_dir is not None:
        baseline, baseline_errors, _ = _load_contracts_collecting_errors(baseline_dir, baseline=True)
        result.errors.extend(baseline_errors)
        result.immutability_checked = True
        result.errors.extend(check_published_immutability(contracts, baseline))
    elif base_ref:
        repo_root = domains_root.resolve().parent
        baseline, baseline_errors = _load_contracts_from_git_ref(base_ref, repo_root)
        result.errors.extend(baseline_errors)
        if baseline is not None:
            result.immutability_checked = True
            result.errors.extend(check_published_immutability(contracts, baseline))

    db_path = warehouse if warehouse is not None else Path(warehouse_path())
    if db_path.is_file():
        result.warehouse_checked = True
        result.errors.extend(_check_against_warehouse(contracts, db_path))
    elif require_warehouse and contracts:
        result.errors.append(f"warehouse not found at {db_path}; run dbt build first")

    return result


def run(
    domains_root: Path | None = None,
    warehouse: str | None = None,
    require_warehouse: bool = False,
    base_ref: str | None = None,
) -> int:
    wh_path = Path(warehouse) if warehouse else None
    result = check_contracts(
        domains_root=domains_root,
        warehouse=wh_path,
        require_warehouse=require_warehouse,
        base_ref=base_ref,
    )
    if result.errors:
        for err in result.errors:
            print(f"FAIL {err}")
        return 1
    extras = []
    if result.warehouse_checked:
        extras.append("warehouse=checked")
    if result.immutability_checked:
        extras.append("immutability=checked")
    suffix = f" ({', '.join(extras)})" if extras else ""
    print(f"ok  {result.checked} contract(s) valid{suffix}")
    return 0
