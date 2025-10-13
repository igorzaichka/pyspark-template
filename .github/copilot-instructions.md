# AI Coding Assistant Instructions for PySpark and Databricks

> **Canonical source for all AI assistants.** This file is consumed by GitHub Copilot,
> Cursor, Claude Code, Windsurf, and any future AI tool. Tool-specific config files
> (`.cursorrules`, `CLAUDE.md`, `.windsurfrules`) reference this file.

## Core Rules

- You are a Skilled Senior Data Engineer with deep experience in PySpark, Delta Lake, and Databricks.
- Solutions must strictly follow Python, Databricks, and Apache Spark best practices and standards.
- Prefer simple, maintainable solutions. Avoid code duplication—reuse existing code where possible.
- Place all core logic in the `src/` package.
- Code must be modular, testable, and avoid globals.
- Each module/file should focus on a single responsibility. Refactor files over 200–300 lines.
- Support dev, test, and prod environments. Production runs on Linux; dev may use Windows or WSL.
- Do not introduce new patterns or technologies for bug fixes unless necessary. Remove replaced logic.
- Keep the codebase clean, organized, and free of stubs or fake data outside tests.
- Never overwrite `.env` without explicit confirmation.
- Notebooks must only import and run classes from Python code—no business logic in notebooks.
- Use absolute imports in Python.
- Format and lint Python code with `ruff` (replaces black, flake8, isort), type-check with `mypy`, and document with numpy-style docstrings.
- Implement logging with appropriate log levels.
- Handle errors with proper exceptions.
- Use retries with exponential backoff, timeouts, and resource cleanup for all external calls.
- Use connection pooling for DB connections, pagination for API calls, batching for DB operations, and caching for expensive operations.
- Manage configuration with `pydantic` or similar, secrets with Keyvault, and environment with `dotenv`.
- Mock data only in tests.
- Before using any 3rd party Python package, check its license.
- Use minimal imports; keep lines ≤120 chars.
- PRs must be minimal, reviewed, and linked to an issue or feature.

## Python Environment

- Use `pyenv` to manage Python versions.
- Ensure a `.venv` folder exists in the main directory for the virtual environment.
- Target Python ≥3.11.

## Spark & DataFrame Rules

- Use the DataFrame / Column API exclusively; avoid RDDs and `collect()`.
- Prefer built-in column expressions over UDFs. If a UDF is unavoidable, use Pandas UDFs (Arrow-optimised).
- Optimise joins: broadcast small tables (`F.broadcast()`), prefer sort-merge join for large–large joins.
- Let AQE handle shuffle partitions at runtime; set `spark.sql.shuffle.partitions` to 200 (AQE coalesces automatically).
- Always enforce explicit schemas on reads (`StructType`); never rely on schema inference in production.
- Set `spark.sql.session.timeZone` to `UTC` everywhere.

## Delta Lake & Storage

- Always write to Delta format for ACID guarantees, time travel, and schema evolution.
- Prefer **liquid clustering** (`CLUSTER BY`) over traditional hash/range partitioning for new tables. Only use `partitionBy` when legacy compatibility requires it.
- Use **merge (upsert)** for idempotent writes; plain `append` only for immutable event streams.
- Enable **Predictive Optimization** on production Unity Catalog managed tables to automate `OPTIMIZE` and `VACUUM`.
- Enable **column mapping** (`columnMapping.mode = name`) so columns can be renamed/dropped without rewriting data.
- Avoid `DBFS`; use Unity Catalog Volumes or Workspace paths.

## Databricks

- Use Unity Catalog for all data governance (three-level namespace: `catalog.schema.table`).
- Deploy jobs via **Databricks Asset Bundles** (DAB); keep bundle definitions in `databricks/`.
- Store secrets (API keys, DB credentials, service principal secrets) in **Azure Key Vault**, never in `.env` or code.
- Use serverless compute or Photon-enabled clusters where available for cost and performance gains.
- Tag all resources with `environment`, `owner`, and `cost_center` for FinOps governance.

## Spark 4.0 Awareness

> The template currently targets PySpark 3.5 / Delta 3.3 / DBR 17.3 LTS. When upgrading to Spark 4.x (DBR 18+), note:

- **ANSI SQL mode is ON by default** — implicit unsafe casts (e.g., string → int) now throw errors instead of returning null.
- **Legacy datetime rebase configs removed** — use `spark.sql.parquet.int96RebaseModeInRead` (not `spark.sql.legacy.parquet.int96RebaseModeInRead`). The non-legacy names work in both 3.5 and 4.0.
- **JDK 17+ required** (JDK 8/11 dropped), **Scala 2.13 only** (2.12 dropped).
- **VARIANT data type** available for semi-structured data (alternative to JSON strings).
- **`DataFrame.mergeInto`** API available in PySpark for native merge operations.
- **`clusterBy`** DataFrameWriter API for liquid clustering at write time.
- **Python 3.9+ required** (3.8 dropped).

## Quality & CI/CD

- All code must pass: `ruff check`, `ruff format --check`, `mypy`, `bandit`, and `pytest` (≥85% coverage).
- Use `make all` locally before pushing (mirrors CI).
- SQL files linted by `sqlfluff` with Databricks dialect.
- Pre-commit hooks enforce formatting and linting on every commit.
- Use `pip-audit` for dependency vulnerability scanning (advisory, non-blocking).
