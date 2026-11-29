# Best Practices

- **Lazy Loading Behavior**: Leverage Spark's lazy evaluation by structuring your transformations effectively and calling [actions](./pyspark-actions.md) only when necessary to optimize computational efficiency.

- **Use DataFrame/Dataset over RDD**: DataFrame and Dataset include several optimization modules that improve the performance of Spark workloads. RDDs can lead to performance issues as Spark doesn't know how to apply optimization techniques and RDDs serialize and deserialize the data when it's distributed across a cluster.

- **Use coalesce() over repartition()**: When you want to reduce the number of partitions, use coalesce() as it performs better with larger datasets due to lower data movement across partitions.

- **Use mapPartitions() over map()**: mapPartitions() allows for heavy initializations (like initializing classes, database connections, etc.) once for each partition instead of doing it on every DataFrame row. This can improve performance when dealing with larger datasets.

- **Use Serialized data formats**: When writing intermediate files, prefer serialized and optimized formats like Avro, Kryo, Parquet, etc. Transformations on these formats perform better than text, CSV, and JSON.

- **Avoid UDFs (User Defined Functions)**: UDFs are a black box to Spark, so it can't apply optimization and you lose all the optimization Spark does on DataFrame/Dataset. Use Spark SQL built-in functions as these functions provide optimization.

- **Cache data in memory**: Spark provides an optimization mechanism to store the intermediate computation of a Spark DataFrame so they can be reused in subsequent actions. This can improve the performance of Spark jobs.

- **Reduce expensive Shuffle operations**: Shuffling is a mechanism Spark uses to redistribute the data across different executors and even across machines. It's an expensive operation as it involves disk I/O, data serialization and deserialization, and network I/O. Try to reduce the number of shuffle operations and remove any unused operations.

- **Disable DEBUG & INFO Logging**: During the development phase of Spark/PySpark application, we usually write debug/info messages to console using println() and logging to a file using some logging framework (log4j). These both methods result in I/O operations hence cause performance issues when you run Spark jobs with greater workloads. Before promoting your jobs to production, remove `println()`/`print()` debugging, set the log level to `WARN` or `ERROR` (for example `spark.sparkContext.setLogLevel("WARN")` or the cluster's log4j configuration), and avoid logging inside per-row code paths such as UDFs.

## Template rules

- Use the DataFrame / Column API only; no RDDs and no `collect()`.
- Prefer built-in column expressions; if a UDF is unavoidable, use a Pandas UDF (Arrow-optimised).
- Broadcast small tables (`F.broadcast()`); prefer sort-merge join for large–large joins.
- Let AQE coalesce shuffle partitions; set `spark.sql.shuffle.partitions` to 200.
- Enforce explicit read schemas (`StructType`); never rely on schema inference in production.
- Set `spark.sql.session.timeZone` to `UTC` everywhere.

## Spark 4.1 runtime notes

Target Databricks Runtime 18 LTS (Spark 4.1 / Scala 2.13). Local tests use PySpark 4.1.4 / Delta 4.4.1 from the
`local-spark` group; Databricks supplies its own Spark/Delta libraries.

- **ANSI SQL mode is on by default**: unsafe implicit casts raise errors instead of returning null. Cast explicitly
  (`F.col(...).cast(...)`) and validate inputs first.
- **Legacy datetime rebase configs are removed**: `session.py` and `databricks.yml` use
  `spark.sql.parquet.int96RebaseModeInRead` / `...InWrite`, not `spark.sql.legacy.parquet.*`.
- **JDK 17+ and Scala 2.13 only**: satisfied by the Java 21 prerequisite.
- **VARIANT** is available for semi-structured data as an alternative to JSON strings.
- **`DataFrame.mergeInto`** is available; `delta_writer.py` uses `DeltaTable.merge()`, which remains supported.
- **Liquid clustering**: the raw writer clusters on `_ingested_at`; enable automatic clustering for eligible Unity
  Catalog tables through supported table DDL.
