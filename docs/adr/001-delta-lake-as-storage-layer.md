# ADR-001: Delta Lake as Default Storage Layer

**Date**: 2026-03-29
**Status**: Accepted

## Context

PySpark projects can write to many storage formats: plain Parquet/CSV, Hudi, Iceberg, or Delta Lake. For Databricks-hosted workloads, the storage layer choice affects ACID guarantees, schema evolution, time travel, incremental processing, and merge (upsert) semantics. The template needs to recommend one format so generated project code and CI configuration are consistent.

## Decision

Delta Lake is the default storage format for all written datasets. The template:

- Enables Delta Lake in local sessions via `configure_spark_with_delta_pip` (see `src/spark/session.py`).
- Sets `spark.sql.extensions` and the Delta catalog only for local sessions in `src/spark/session.py`; the Databricks runtime provides Delta natively.
- Sets `spark.databricks.delta.*` table-property defaults in the `spark_conf` variable of `databricks/databricks.yml`, enforced on job clusters by the cluster policy.
- Provides `write_delta()` and `merge_delta()` in `src/writers/delta_writer.py`.
- Uses `FAILFAST` mode in readers and schema enforcement to protect Delta table quality at ingestion time.

## Consequences

**Easier:**

- ACID transactions on local and Databricks environments share the same API.
- `merge_delta()` provides safe, idempotent upserts — pipelines can be retried without producing duplicates.
- Schema enforcement and evolution are handled natively by Delta.
- Time travel enables point-in-time debugging and rollback.

**Harder / Trade-offs accepted:**

- Local PySpark sessions require `delta-spark` as a dependency, which adds startup overhead.
- Teams using a non-Databricks Spark environment (e.g. EMR or standalone) need to manage Delta JARs separately.
- Projects targeting open table formats (Iceberg, Hudi) will need to swap out the session factory and writers.
