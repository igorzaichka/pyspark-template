# src

All pipeline logic, packaged as the application wheel. Notebooks in `databricks/notebooks/` only import
and call `src/`; bundle code in `databricks/` must not import it.

| Path | Role |
| --- | --- |
| `main.py` | CLI entry point: starts Spark, optionally runs a configured pipeline |
| `config/settings.py` | Pydantic settings from environment variables / `.env` (nonsecret) |
| `spark/session.py` | Local Delta-enabled `SparkSession`, or reuse of the Databricks session |
| `readers/` | `batch_reader.py` (file, table, JDBC sources), `csv_reader.py`; explicit schemas |
| `transformations/` | `bronze.py` (deduplication), `marts.py` (SSOT and marts), `example.py` (helpers) |
| `writers/` | `delta_writer.py` (path-based Delta), `catalog_writer.py` (Unity Catalog tables and merges) |
| `pipelines/` | `models.py` (config contract), `checkpoints.py`, `raw.py`, `bronze.py`, `runner.py`, `customers.py` (example wiring) |

Run a pipeline (needs access to the configured catalogs and Volumes):

```bash
poetry run python -m src.main --config examples/customer_pipeline.json
```

Rules: DataFrame API only (no RDDs, no `collect()`), explicit read schemas, UTC, merges for idempotent
Delta writes, no secrets. See the [codemap](../ARCHITECTURE.md#codemap) and [AGENTS.md](../AGENTS.md).
