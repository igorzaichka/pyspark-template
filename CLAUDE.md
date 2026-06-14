# Claude Code Instructions

> All AI coding rules are defined in `.github/copilot-instructions.md`.
> This file makes those rules available to Claude Code (claude-code CLI / Anthropic).

Read and follow all instructions in [.github/copilot-instructions.md](.github/copilot-instructions.md).

## Quick Reference

- **Language**: Python ≥3.11 — PySpark 4.0 / Delta 4.0 / DBR 17.3 LTS
- **Toolchain**: `ruff` (lint + format), `mypy` (types), `bandit` (security), `pytest` (tests ≥85% coverage)
- **Run all checks**: `make all` (format → lint → test)
- **Source code**: `src/` — config, spark session, readers, transformations, writers
- **Tests**: `tests/` — pytest with session-scoped Spark fixture
- **Databricks**: `databricks/` — Asset Bundles with Python mutators
- **SQL**: `sql/` — linted by `sqlfluff` (Databricks dialect)
- **No business logic in notebooks** — notebooks only import and call `src/`
- **Secrets in Azure Key Vault** — never in `.env` or code
- **Delta Lake writes**: prefer merge (upsert) for idempotency; liquid clustering over partitioning
- **DataFrame API only** — no RDDs, no `collect()`, no UDFs unless Pandas UDFs are unavoidable
