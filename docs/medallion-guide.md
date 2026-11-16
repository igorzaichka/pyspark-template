# Batch medallion template

Start with [the architecture](../ARCHITECTURE.md), then adapt
[`examples/customer_pipeline.json`](../examples/customer_pipeline.json) and
[`src/pipelines/customers.py`](../src/pipelines/customers.py) to your domain.
The template targets PySpark 4 / Delta 4 and Unity Catalog.

## Layer contracts and ownership

| Catalog | Owner | Contract |
| --- | --- | --- |
| `raw` | Source ingestion team | Append unchanged payloads plus `_ingested_at` and `_run_id`; retain iterations. |
| `bronze` | Source ingestion team | Normalize headers and consolidate latest business-key records; merge or rebuild. |
| `silver` | Central SSOT team | Publish standard company objects using joins and business transformations. |
| `gold` | Product team | Publish use case marts from bronze, silver, or both in a custom transform. |

Use environment-specific catalog names in configuration. Identifiers must be
lowercase `catalog.schema.table`. Readers/writers never create catalogs, schemas,
grants, or recipients. The customer example deduplicates bronze, trims customer names
and capitalizes countries in silver, then counts active customers by country in gold.
Set `gold_source` to `bronze` to bypass silver. There are no generated business records
outside tests; supply your own source data.

## Set up and run

1. Install Python 3.11–3.13, Java 21, and Poetry 2.5.1; run `poetry install --with dev,local-spark,databricks-bundle`.
2. Review and execute [`sql/bootstrap.sql`](../sql/bootstrap.sql) in your Unity
   Catalog metastore. Configure managed storage and team grants separately.
3. Upload your CSV to `/Volumes/raw/landing/customer_files/customers.csv`, with
   headers `Customer ID,Name,Country,Status,Updated At` matching the explicit schema.
   Business keys and source-owned UTC update timestamps cannot be null.
4. Review table names, keys, timestamp ordering, and source options in the JSON
   specification. Keep credentials out of committed configuration.
5. Run the Databricks notebook using its `config_path` widget, or run
   `poetry run python -m src.main --config examples/customer_pipeline.json` in an
   environment with access to the configured catalogs and Volumes.

Standalone Spark has no Unity Catalog or Databricks Volumes. For local experiments,
use local source paths and `spark_catalog.default.<table>` for every destination,
including checkpoints. Native Windows Spark also needs Hadoop Windows tooling;
Use the repository's `Dockerfile.test` to run the Linux suite with
`make test-docker` or the Docker commands in [README.md](../README.md#linux-docker-container).
The container includes Python, Java, and the locked dependencies.

## Incremental ingestion and recovery

Each run fixes one UTC upper bound before reading. With `watermark_column`, raw
reads `(last_successful_upper, current_upper]` from the source timestamp. Initial
runs read all nonfuture records. Without a cursor, every run appends a full snapshot.
Empty increments still advance progress. Raw adds lineage only: no renaming,
deduplication, business status filters, or business transformations.
Delta enforces append-only history, with liquid clustering on `_ingested_at`
([clustering reference](https://docs.databricks.com/aws/en/tables/clustering)).
Existing raw tables must already set `delta.appendOnly=true`; ingestion fails
before writing to an unprotected table.

`raw.pipeline_control.checkpoints` holds separate `raw` and `bronze` rows keyed by
pipeline ID and stage. Progress advances only after its data write succeeds. These
are separate transactions: a crash between append and checkpoint can replay raw rows.
The contract is **at least once**, with bronze consolidation handling replay.
Serialize writers for each pipeline/table set, including across different jobs.

Bronze merge reads new raw batches and selects one row per business key, ordered by
configured source sequence columns, `_ingested_at`, then a deterministic business-row
hash. Merge uses the same ordering to prevent stale replacement
([merge reference](https://docs.databricks.com/aws/en/delta/merge)). Overwrite and
missing-target bootstrap read full raw history; incremental slices never replace
the complete bronze table. Bronze cannot advance beyond committed raw progress.

Retry the whole pipeline with a fresh run timestamp. After a silver/gold failure,
earlier commits remain and publication runs again after raw/bronze complete. Completed
stage bounds cannot be reused: non-increasing bounds fail. A bronze-only retry may
call `consolidate_bronze` with the successful raw bound and existing checkpoint store.
Do not manually advance checkpoints after failures.

Timestamp extraction assumes committed rows are visible before their bound advances
and timestamps change on every update. Late/backdated data, deletes, cross-source
transactions, and CDC require source-specific reconciliation. An overwrite rebuild
uses latest raw observations; it does not infer source deletions. Review raw history
retention and VACUUM policies separately.

## Extend sources and business objects

`read_batch` supports CSV, JSON, Parquet, Delta paths/catalog tables, JDBC, and
registered Spark providers. Every source supplies an explicit Spark JSON schema.
JDBC takes `url` and exactly one of `dbtable`/`query` in options. Supply secret options
at runtime from your platform secret manager, and install required JDBC drivers.

For proprietary APIs, implement/register a Python `DataSource` and batch reader,
then set `source.format` to its registered name. Providers may use options without
a path. Connector owners implement retry, pagination, and incremental guarantees;
follow the [official DataSource guide](https://docs.databricks.com/aws/en/pyspark/datasources).

Keep reusable transforms in `src/transformations/` and domain orchestration in
`src/pipelines/`. Inject company-owned `silver_transform` and product-owned
`gold_transform` into `run_pipeline`. Transforms can read additional authorized
tables for joins. Notebooks remain launchers. Silver/gold use full-refresh overwrite
in this skeleton; add domain-specific merge behavior when needed.

## Deployment and sharing

Bronze record hashes serialize timestamp values at full microsecond precision.
When upgrading a bronze table created with the earlier millisecond hash format,
run the pipeline once with `bronze_mode: "overwrite"` to rebuild hashes from the
complete retained raw history before returning to merge mode. Use a fresh batch
upper bound; previously committed stage bounds cannot be reused. Rebuilding from
raw does not infer source deletions.

The bundle builds a wheel and syncs the notebook/specification. `medallion_example`
has no schedule and allows one concurrent run. Supply an existing Unity Catalog-enabled
DBR 18 LTS cluster as `existing_cluster_id`; configure workspace authentication and
bundle variables for your environment. `dev_local` loads only developer-local jobs;
use `development` or `release` for the shared example. See
[`databricks/README.md`](../databricks/README.md) for validation instructions.

Delta Sharing exposes reviewed published tables to approved regions, organizations,
and marketplaces. [`docs/delta-sharing.md`](delta-sharing.md) is an operator
reference; pipelines never execute sharing SQL. Provision recipients and grants
separately, and review compatibility, regional availability, and egress before sharing.
See the [Databricks sharing overview](https://docs.databricks.com/aws/en/delta-sharing/).
