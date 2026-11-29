"""Verify lockfile audits cover dependencies absent from the active environment."""

import subprocess
import sys
from pathlib import Path

import pytest
from scripts import audit_dependencies


@pytest.mark.parametrize("returncode", [0, 1, 2])
def test_audit_covers_all_lock_variants(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, returncode: int) -> None:
    lock = """
[[package]]
name = "numpy"
version = "2.4.6"
markers = "python_version < '3.12'"
groups = ["local-spark"]
[[package]]
name = "numpy"
version = "2.5.4"
markers = "python_version >= '3.12'"
groups = ["local-spark"]
[[package]]
name = "pywin32"
version = "311"
markers = "sys_platform == 'win32'"
groups = ["local-databricks"]
"""
    (tmp_path / "poetry.lock").write_text(lock, encoding="utf-8")
    monkeypatch.setattr(audit_dependencies, "__file__", str(tmp_path / "scripts" / "audit_dependencies.py"))
    output = tmp_path / "reports" / "audit.json"
    monkeypatch.setattr(sys, "argv", ["audit", "--format", "json", "--output", str(output)])

    audited: list[list[str]] = []

    def audit(command: list[str], *, check: bool) -> subprocess.CompletedProcess[str]:
        requirements = Path(command[command.index("--requirement") + 1])
        entries = requirements.read_text(encoding="utf-8").splitlines()
        assert len({entry.split("==")[0] for entry in entries}) == len(entries)
        audited.append(entries)
        assert command[:3] == [sys.executable, "-m", "pip_audit"]
        assert "--no-deps" in command and "--disable-pip" in command
        report = output if len(audited) == 1 else output.with_stem("audit.variants-2")
        assert command[-4:] == ["--format", "json", "--output", str(report)]
        assert output.parent.is_dir()
        assert check is False
        return subprocess.CompletedProcess(command, returncode)

    monkeypatch.setattr(subprocess, "run", audit)
    assert audit_dependencies.main() == returncode
    assert audited == [["numpy==2.4.6", "pywin32==311"], ["numpy==2.5.4"]]
