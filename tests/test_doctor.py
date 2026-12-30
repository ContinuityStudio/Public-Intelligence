from __future__ import annotations

import shutil

from pi_platform import doctor
from pi_platform.config import REPO_ROOT


def _copy_repo_files(tmp_path):
    (tmp_path / "transform").mkdir()
    for rel in (".python-version", "transform/dbt_project.yml", "transform/profiles.yml"):
        shutil.copy(REPO_ROOT / rel, tmp_path / rel)
    shutil.copytree(REPO_ROOT / "tests" / "fixtures", tmp_path / "tests" / "fixtures")
    return tmp_path


def test_doctor_passes_on_this_repo(capsys):
    assert doctor.run() == 0
    out = capsys.readouterr().out
    assert out.count("ok  ") == len(doctor.CHECKS) and "Your setup is ready." in out


def test_doctor_reports_every_failure_and_exits_non_zero(tmp_path, monkeypatch, capsys):
    root = _copy_repo_files(tmp_path)
    (root / ".python-version").write_text("3.99\n")
    (root / "transform" / "profiles.yml").write_text("other: {}\n")
    (root / "tests" / "fixtures" / "arcgis" / "sr_rows.json").unlink()
    monkeypatch.setattr(doctor, "PACKAGES", ("duckdb", "not_a_package"))
    assert doctor.run(root) == 1
    out = capsys.readouterr().out
    assert out.count("FAIL") == 4  # the DuckDB check still runs and passes
    for text in ("need 3.99", "cannot import not_a_package", "no profile named", "missing sr_rows.json", "4 check(s)"):
        assert text in out
