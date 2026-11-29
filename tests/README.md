# tests

Pytest suite: unit tests and local Delta integration tests, including checkpoint failures and replay.

- `conftest.py`: session-scoped `spark` fixture; one local Delta-enabled session for the whole run,
  with Databricks environment variables removed to force local mode.
- `test_<area>.py`: one module per `src/` area (readers, writers, transformations, pipelines, `main`).
- `test_medallion_integration.py`: raw history, checkpoint-failure replay, and publication on real Delta.
- `test_bundle_resources.py`, `test_bundle_paths.py`: import the `databricks/` bundle packages
  (`resources`, `jobs`) and check generated resources and job paths; need the `databricks-bundle` group.
- `test_dependency_audit.py`: checks `scripts/audit_dependencies.py`.

```bash
make test                                   # full suite; fails below 85% branch coverage
poetry run pytest tests/test_pipelines.py   # focused run
make test-docker                            # Linux container; no local Java needed
```

Requires Java 21 and `poetry install --with dev,local-spark,databricks-bundle`. Native Windows Spark is
not supported; use WSL or `make test-docker`. Run the full suite before submitting changes.
