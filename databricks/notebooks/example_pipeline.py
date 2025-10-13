# Databricks notebook source
"""Example notebook — demonstrates how to use src/ modules from a Databricks notebook.

Business logic lives in ``src/``. Notebooks only import, configure, and call
pipeline code. This keeps notebooks thin, testable code in Python modules, and
avoids duplicating logic between notebooks and jobs.
"""

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Load configuration and create SparkSession

# COMMAND ----------

from src.config.settings import Settings
from src.spark.session import create_spark_session

settings = Settings()
spark = create_spark_session(app_name=settings.spark_app_name)

print(f"Environment : {settings.environment}")
print(f"Spark version: {spark.version}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Read source data

# COMMAND ----------

from pyspark.sql.types import IntegerType, StringType, StructField, StructType

from src.readers.csv_reader import read_csv

schema = StructType(
    [
        StructField("id", IntegerType(), nullable=False),
        StructField("name", StringType(), nullable=False),
        StructField("status", StringType(), nullable=False),
    ]
)

df_raw = read_csv(spark, path=settings.input_path, schema=schema)
display(df_raw)  # noqa: F821 — Databricks built-in

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Apply transformations

# COMMAND ----------

from src.transformations.example import add_ingestion_timestamp, filter_active_records, normalize_column_names

df_transformed = (
    df_raw.transform(filter_active_records).transform(normalize_column_names).transform(add_ingestion_timestamp)
)
display(df_transformed)  # noqa: F821

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Write to Delta

# COMMAND ----------

from src.writers.delta_writer import merge_delta

merge_delta(
    spark=spark,
    source=df_transformed,
    target_path=settings.output_path,
    merge_keys=["id"],
)

print(f"Pipeline complete — wrote to {settings.output_path}")
