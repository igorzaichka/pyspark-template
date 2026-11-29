# Databricks Best Practices

Key practices enforced by this template, with links to official documentation.

## Compute

- Use **serverless compute** or **Photon-enabled clusters** for cost and performance gains.
- Tag all clusters with `environment`, `owner`, and `cost_center` for FinOps governance.
- Run pipeline code on **job clusters** or serverless jobs compute, not on a SQL warehouse or always-on
  all-purpose clusters. Use the workspace's default serverless warehouse only for ad-hoc data review.
- Back job clusters with **instance pools**: an on-demand driver pool and a spot worker pool
  (`spot_bid_max_price: -1`), with no idle instances. A lost driver fails the run; lost workers are retried.
- Enforce runtime, pools, access mode and Spark config with a **cluster policy**.
- Use **Databricks Asset Bundles** (DAB) for repeatable deployment — see `databricks/` and
  [ADR 0003](adr/0003-bundle-resources-yaml-vs-python.md) for YAML vs Python resources.

## Data Governance

- Use **Unity Catalog** with three-level namespaces (`catalog.schema.table`) for all data access.
- Grant permissions at the schema level, not per-table. Use groups, not individual users.
- Store secrets in **Azure Key Vault**, never in `.env`, code, or notebook widgets.

## Delta Lake

- Enable **liquid clustering** (`CLUSTER BY`) instead of traditional partitioning for new tables.
- Enable **Predictive Optimization** on production managed tables to automate `OPTIMIZE` and `VACUUM`.
- Use **merge (upsert)** for idempotent writes. Append-only for immutable event streams.
- Enable **column mapping** (`columnMapping.mode = name`) for safe column renames and drops.
- Avoid `DBFS`; use Unity Catalog **Volumes** or workspace paths.

## Notebooks

- Notebooks must only **import and call** classes from `src/` — no business logic in notebooks.
- See `databricks/notebooks/example_pipeline.py` for the reference pattern.

## Performance

- Follow [architectural principles for performance efficiency](https://docs.databricks.com/en/lakehouse-architecture/performance-efficiency/best-practices.html).
- Use the latest Spark and Delta Lake [optimization settings](https://docs.databricks.com/en/delta/best-practices.html).
- Review the [Optimize Databricks Workloads Guide](https://www.databricks.com/discover/pages/optimize-data-workloads-guide).

## Error Handling & Observability

- Implement [structured error handling](https://docs.databricks.com/en/error-messages/index.html).
- Follow [notebook engineering best practices](https://docs.databricks.com/en/notebooks/best-practices.html).

## Governance

- Follow [Unity Catalog best practices](https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/best-practices).
- Apply [Apache Spark best practices](apache-spark-best-practices.md) for all DataFrame operations.
