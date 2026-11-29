# PySpark Style Guide

This project enforces the conventions below. For deeper reference, see:

- [Palantir PySpark Style Guide](https://github.com/palantir/pyspark-style-guide)
- [MrPowers Spark Style Guide](https://github.com/MrPowers/spark-style-guide/blob/main/PYSPARK_STYLE_GUIDE.md)

## Column API — Not RDDs

Use the DataFrame / Column API exclusively. Never use RDDs, `collect()`, or
`toPandas()` in production pipelines. If you need Python logic on rows, use
Pandas UDFs (Arrow-optimised).

```python
# ✅ Good — Column API
df = df.filter(F.col("status") == "active").withColumn("upper_name", F.upper(F.col("name")))

# ❌ Bad — RDD / collect
rows = df.collect()
filtered = [r for r in rows if r["status"] == "active"]
```

## Chaining Transforms

Chain pure transformation functions using `.transform()` for readability:

```python
result = (
    df_raw
    .transform(filter_active_records)
    .transform(normalize_column_names)
    .transform(add_ingestion_timestamp)
)
```

## Column References

Prefer `F.col("name")` over `df.name` or `df["name"]` — it's explicit and
works across joins without ambiguity.

## Naming Conventions

| Element | Convention | Example |
|---------|-----------|---------|
| DataFrames | `df_` prefix or descriptive | `df_raw`, `df_employees` |
| Columns | `snake_case` | `hire_date`, `total_salary` |
| Functions | verb + noun | `filter_active_records()` |
| Constants | `UPPER_SNAKE` | `DEFAULT_OPTIONS` |

## Schema Enforcement

Always define schemas explicitly using `StructType` — never rely on inference:

```python
schema = StructType([
    StructField("id", IntegerType(), nullable=False),
    StructField("name", StringType(), nullable=False),
])
df = spark.read.schema(schema).options(**opts).csv(path)
```

## Imports

Use `pyspark.sql.functions as F` and `pyspark.sql.types` — avoid `from pyspark.sql.functions import *`.
