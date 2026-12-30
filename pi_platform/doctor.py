"""pi doctor: check a contributor's setup. One line per check; non-zero exit when any check fails."""

from __future__ import annotations

import importlib
import sys
from collections.abc import Callable
from pathlib import Path

from pi_platform.config import REPO_ROOT

# One import per part of the stack. All of them come from `uv sync`, dev group included.
PACKAGES = ("anthropic", "dagster", "dbt.cli.main", "duckdb", "pandas", "pandera", "pyarrow", "pytest")
FIXTURES = ("sr_layer.json", "sr_rows.json", "wards_layer.json", "wards_rows.geojson")


class CheckFailed(Exception):
    """The message says what is wrong and how to fix it."""


def check_python(root: Path) -> str:
    wanted = (root / ".python-version").read_text(encoding="utf-8").strip()
    actual = ".".join(str(n) for n in sys.version_info[:3])
    if actual.split(".")[:2] != wanted.split(".")[:2]:
        raise CheckFailed(f"Python {actual}, need {wanted}. Run `uv python install {wanted}`, then `uv sync`")
    return actual


def check_packages(root: Path) -> str:
    missing = []
    for name in PACKAGES:
        try:
            importlib.import_module(name)
        except ImportError:
            missing.append(name.split(".")[0])
    if missing:
        raise CheckFailed(f"cannot import {', '.join(missing)}. Run `uv sync`")
    return f"{len(PACKAGES)} key packages import"


def check_dbt_profile(root: Path) -> str:
    import yaml

    project = yaml.safe_load((root / "transform" / "dbt_project.yml").read_text(encoding="utf-8"))
    path = root / "transform" / "profiles.yml"
    if not path.is_file():
        raise CheckFailed(f"{path} not found. Restore it with `git checkout -- transform/profiles.yml`")
    if project["profile"] not in (yaml.safe_load(path.read_text(encoding="utf-8")) or {}):
        raise CheckFailed(f"{path} has no profile named '{project['profile']}'")
    return project["profile"]


def check_duckdb_extensions(root: Path) -> str:
    import duckdb

    with duckdb.connect() as con:
        for name, repo in (("spatial", ""), ("h3", " from community")):
            try:
                con.execute(f"install {name}{repo}")
                con.execute(f"load {name}")
            except duckdb.Error as exc:
                raise CheckFailed(
                    f"DuckDB extension '{name}' does not load. The first run needs internet access. {exc}"
                ) from exc
        con.execute("select st_point(18.4, -33.9), h3_latlng_to_cell_string(-33.9, 18.4, 8)")
    return "spatial, h3"


def check_fixtures(root: Path) -> str:
    folder = root / "tests" / "fixtures" / "arcgis"
    missing = [f for f in FIXTURES if not (folder / f).is_file()]
    if missing:
        raise CheckFailed(f"missing {', '.join(missing)} in {folder}. Run `git checkout -- tests/fixtures`")
    return f"{len(FIXTURES)} files"


CHECKS: tuple[tuple[str, Callable[[Path], str]], ...] = (
    ("Python version", check_python),
    ("Dependencies (uv sync)", check_packages),
    ("dbt profile", check_dbt_profile),
    ("DuckDB extensions", check_duckdb_extensions),
    ("Test fixtures", check_fixtures),
)


def run(root: Path | None = None) -> int:
    root = root or REPO_ROOT
    failed = 0
    for label, check in CHECKS:
        try:
            print(f"ok    {label}: {check(root)}")
        except Exception as exc:  # one broken check must not hide the others
            failed += 1
            print(f"FAIL  {label}: {exc}")
    print(f"{failed} check(s) failed" if failed else "Your setup is ready.")
    return 1 if failed else 0
