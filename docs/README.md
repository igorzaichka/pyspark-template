# Documentation index

Start with [ARCHITECTURE.md](../ARCHITECTURE.md) and the [batch medallion guide](medallion-guide.md).

## Architecture & decisions

- [medallion-guide.md](medallion-guide.md): set up, run, and extend the batch medallion template; layer contracts, ingestion, and recovery.
- [architecture/medallion-design.md](architecture/medallion-design.md): medallion pipeline design, ownership boundaries, options, and recommendation.
- [adr/README.md](adr/README.md): ADR format, status lifecycle, and index.
- [adr/001-delta-lake-as-storage-layer.md](adr/001-delta-lake-as-storage-layer.md): Delta Lake as the default storage layer.
- [adr/0002-use-batch-medallion-stages.md](adr/0002-use-batch-medallion-stages.md): explicit batch medallion stages with replayable raw history.
- [adr/0003-bundle-resources-yaml-vs-python.md](adr/0003-bundle-resources-yaml-vs-python.md): bundle resources in YAML by default, Python when values are computed.
- [DEEP.md](DEEP.md): data engineering principles (simplicity, reliability, cost, scalability, security, governance, monitoring).

## Spark & PySpark

- [apache-spark.md](apache-spark.md): Spark architecture, applications, APIs, partitions, transformations, actions, and structured API execution.
- [apache-spark-best-practices.md](apache-spark-best-practices.md): Spark best practices, template rules, and Spark 4.1 runtime notes.
- [pyspark-style-guide.md](pyspark-style-guide.md): PySpark conventions enforced by the template (Column API, chaining, naming, schemas, imports).
- [pyspark-actions.md](pyspark-actions.md): list of Spark actions with API links.
- [pyspark-internal-type-representations.md](pyspark-internal-type-representations.md): Spark SQL data types and their Python value types.
- `images/`: diagrams used by `apache-spark.md`.

## Databricks

- [databricks.md](databricks.md): Databricks platform overview and reference links.
- [databricks-best-practices.md](databricks-best-practices.md): compute, governance, Delta Lake, notebooks, performance, and observability practices.
- [databricks-naming-conventions.md](databricks-naming-conventions.md): naming rules for workspace and Unity Catalog objects.
- [delta-sharing.md](delta-sharing.md): operator-managed Delta Sharing of published tables.
- Bundle setup and deployment: [databricks/README.md](../databricks/README.md).

## Dependencies

- [dependencies.md](dependencies.md): dependency groups, security and license audits, upgrade policy.
