# AGENTS.md

Batch PySpark/Delta medallion template for Databricks Runtime 18 LTS (Spark 4.1), deployed with Asset Bundles.
Canonical instructions for every AI assistant; `CLAUDE.md` and `.github/copilot-instructions.md` only import this file.

## Commands

Python 3.11–3.13 in root `.venv`, Java 21. Run from the repository root.

- `poetry install --with dev,local-spark,databricks-bundle`: install for local development and tests.
- `make all`: format, lint (ruff, mypy), and test (pytest, ≥85% branch coverage). CI also runs format check,
  SQLFluff, Markdown, Bandit, advisory audit, and a wheel build.
- `make test-docker`: full suite in a Linux container (use on Windows, where local Spark tests are unsupported).
- `poetry run pytest tests/test_<area>.py`: focused tests; run the full suite before submitting.
- `make security`: dependency audit, then Bandit (stops on audit findings).
- `poetry run pre-commit run --all-files`: hooks, including SQLFluff and Markdown checks.
- `cd databricks && databricks bundle validate --target development`: check bundle changes (needs a workspace).

## Layout

- `src/`: all logic (config, spark, readers, transformations, writers, pipelines). `tests/`: pytest, shared `spark`
  fixture.
- `databricks/`: bundle — `jobs/` (Python), `resources/` (YAML static, Python computed), `apps/`, thin `notebooks/`.
- `sql/`: SQLFluff, Databricks dialect. `docs/adr/`: decisions; add an ADR for architectural changes.

## Rules

- No business logic in notebooks or bundle code; notebooks import and call `src/`.
- Bundle Python must not import `src/`: deployment CI installs only `databricks-bundles`.
- YAML for static bundle resources; Python only for derived, conditional, or normalized values
  ([ADR 0003](docs/adr/0003-bundle-resources-yaml-vs-python.md)). `dev_local` deploys no shared infrastructure.
- Pipeline code runs on job clusters (on-demand driver, spot workers) or serverless jobs — never a SQL warehouse.
- DataFrame API only: no RDDs, no `collect()`, Pandas UDFs only when unavoidable, explicit read schemas, UTC.
- Delta writes: merge for idempotency, append only for immutable events, liquid clustering over partitioning.
- Secrets in Azure Key Vault only — never in code, `.env`, or widgets. Never overwrite `.env` without confirmation.
- Tag resources with `environment`, `owner`, `cost_center`.
- Check the license of any new dependency; pin it (see [docs/dependencies.md](docs/dependencies.md)).
- Bug fixes do not introduce new patterns; remove replaced logic. No stubs or mock data outside tests.
- External calls need timeouts, retries with backoff, and cleanup.

## Style

Ruff (≤120 chars, absolute imports), mypy-annotated functions, NumPy docstrings, `snake_case` / `PascalCase`.
Databricks object names follow [docs/databricks-naming-conventions.md](docs/databricks-naming-conventions.md).

## Reference

- Spark rules and Spark 4.1 runtime notes: [docs/apache-spark-best-practices.md](docs/apache-spark-best-practices.md)
- Delta, compute, and governance: [docs/databricks-best-practices.md](docs/databricks-best-practices.md)
- Architecture and invariants: [ARCHITECTURE.md](ARCHITECTURE.md); bundle setup: [databricks/README.md](databricks/README.md)

## Commits

Small focused commits with `feat:`/`fix:`/`chore:` prefixes and tests, pushed to `main` after `make all` passes.
Outside pull requests are not accepted ([CONTRIBUTING.md](CONTRIBUTING.md)); `main` blocks force-pushes.
