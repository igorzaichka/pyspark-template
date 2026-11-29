"""Audit every package/version in poetry.lock, including optional/platform groups."""

import argparse
import subprocess  # nosec B404: runs this interpreter's pip_audit module only
import sys
import tempfile
import tomllib
from pathlib import Path


def main() -> int:
    """Run pip-audit without installing or resolving the already locked packages."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", default="columns", choices=["columns", "json", "cyclonedx-json", "markdown"])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    lock = tomllib.loads((root / "poetry.lock").read_text(encoding="utf-8"))
    packages = sorted({(package["name"], package["version"]) for package in lock["package"]})
    # Intentionally omit markers so Windows/Linux and Python-specific variants are all audited.
    # pip-audit rejects two versions of one package in a single requirements set.
    batches: list[dict[str, str]] = []
    for name, version in packages:
        batch = next((batch for batch in batches if name not in batch), None)
        if batch is None:
            batch = {}
            batches.append(batch)
        batch[name] = version
    status = 0
    with tempfile.TemporaryDirectory(prefix="pyspark-dependency-audit-") as temporary:
        requirements = Path(temporary) / "locked-requirements.txt"
        command = [
            sys.executable,
            "-m",
            "pip_audit",
            "--requirement",
            str(requirements),
            "--no-deps",
            "--disable-pip",
            "--progress-spinner",
            "off",
            "--format",
            args.format,
        ]
        print(f"Auditing {len(packages)} locked package versions across all groups and platforms.", flush=True)
        for index, batch in enumerate(batches, start=1):
            requirements.write_text(
                "".join(f"{name}=={version}\n" for name, version in batch.items()), encoding="utf-8"
            )
            invocation = command.copy()
            if args.output:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                report = args.output if index == 1 else args.output.with_stem(f"{args.output.stem}.variants-{index}")
                invocation.extend(["--output", str(report)])
            # Fixed argv list (sys.executable -m pip_audit, argparse-validated format), no shell.
            status = max(status, subprocess.run(invocation, check=False).returncode)  # nosec B603
    return status


if __name__ == "__main__":
    raise SystemExit(main())
