"""Check job references against the files synchronized to the workspace."""

import json
import runpy
from pathlib import Path

from databricks.bundles.jobs import Job


def test_medallion_job_uses_imported_notebook_path() -> None:
    root = Path(__file__).resolve().parents[1]
    job: Job = runpy.run_path(str(root / "databricks/jobs/medallion.py"))["medallion_example"]
    payload = json.loads(json.dumps(job.as_dict()))
    notebook_task = payload["tasks"][0]["notebook_task"]
    notebook = root / "databricks/notebooks/example_pipeline.py"
    assert notebook.read_text(encoding="utf-8").startswith("# Databricks notebook source")

    # Workspace import removes a notebook's source extension; absolute paths are not translated by the CLI.
    workspace_notebook = notebook.relative_to(root).with_suffix("").as_posix()
    assert notebook_task["notebook_path"] == f"${{workspace.file_path}}/{workspace_notebook}"

    # The pipeline specification is a regular workspace file and keeps its extension.
    config = root / "examples/customer_pipeline.json"
    assert config.is_file()
    config_reference = f"${{workspace.file_path}}/{config.relative_to(root).as_posix()}"
    assert notebook_task["base_parameters"]["config_path"] == config_reference
