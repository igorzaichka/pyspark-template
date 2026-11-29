"""Behavior tests for deterministic bronze source preparation."""

from datetime import datetime

import pytest
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import StringType, StructField, StructType, TimestampType

from src.transformations.bronze import prepare_bronze

_SCHEMA = StructType(
    [
        StructField("Customer ID", StringType()),
        StructField("Name", StringType()),
        StructField("Updated At", TimestampType()),
        StructField("_ingested_at", TimestampType()),
        StructField("_run_id", StringType()),
    ]
)
_EARLIER = datetime(2025, 1, 1)
_LATER = datetime(2025, 1, 2)


def test_prepare_bronze_prefers_source_sequence_then_ingestion(spark: SparkSession) -> None:
    df = spark.createDataFrame(
        [
            ("1", "stale source", _EARLIER, _LATER, "run"),
            ("1", "latest source", _LATER, _EARLIER, "run"),
            ("2", "earlier ingestion", _LATER, _EARLIER, "run"),
            ("2", "latest ingestion", _LATER, _LATER, "run"),
        ],
        _SCHEMA,
    )
    result = prepare_bronze(df, keys=["customer_id"], sequence_by=["updated_at", "_ingested_at"])
    assert result.count() == 2
    assert result.filter("name IN ('latest source', 'latest ingestion')").count() == 2
    assert {"_ingested_at", "_run_id", "_record_hash"} <= set(result.columns)
    assert "_bronze_row_number" not in result.columns


def test_prepare_bronze_hash_breaks_sequence_ties(spark: SparkSession) -> None:
    df = spark.createDataFrame([("1", "Alice", _LATER, _LATER, "run"), ("1", "Bob", _LATER, _LATER, "run")], _SCHEMA)
    candidates = prepare_bronze(df, keys=["customer_id", "name"], sequence_by=["updated_at", "_ingested_at"])
    expected = candidates.orderBy(F.col("_record_hash").desc()).limit(1)
    result = prepare_bronze(df.repartition(2), keys=["customer_id"], sequence_by=["updated_at", "_ingested_at"])
    assert result.exceptAll(expected).isEmpty()
    assert expected.exceptAll(result).isEmpty()


def test_prepare_bronze_hash_ignores_metadata_and_column_order(spark: SparkSession) -> None:
    df = spark.createDataFrame([("1", None, _LATER, _EARLIER, "first")], _SCHEMA)
    reordered = (
        df.select("_run_id", "Updated At", "Name", "Customer ID", "_ingested_at")
        .withColumn("_run_id", F.lit("second"))
        .withColumn("_ingested_at", F.lit(_LATER))
        .withColumn("_record_hash", F.lit("previous hash"))
    )
    first = prepare_bronze(df, keys=["customer_id"], sequence_by=["updated_at"])
    second = prepare_bronze(reordered, keys=["customer_id"], sequence_by=["updated_at"])
    assert first.select("_record_hash").exceptAll(second.select("_record_hash")).count() == 0
    assert first.filter(F.length("_record_hash") == 64).count() == 1


@pytest.mark.parametrize("timestamp_type", ["TIMESTAMP", "TIMESTAMP_NTZ"])
def test_prepare_bronze_preserves_microseconds_in_tie_breaks(spark: SparkSession, timestamp_type: str) -> None:
    schema = f"id STRING, version INT, observed_at {timestamp_type}, _ingested_at TIMESTAMP, _run_id STRING"
    rows = [
        ("1", 1, _LATER.replace(microsecond=100001), _LATER, "run"),
        ("1", 1, _LATER.replace(microsecond=100002), _LATER, "run"),
    ]
    source = spark.createDataFrame(rows, schema).coalesce(1)
    candidates = prepare_bronze(source, keys=["id", "observed_at"], sequence_by=["version", "_ingested_at"])
    assert candidates.select("_record_hash").distinct().count() == 2

    first = prepare_bronze(source, keys=["id"], sequence_by=["version", "_ingested_at"])
    reversed_source = spark.createDataFrame(list(reversed(rows)), schema).coalesce(1)
    second = prepare_bronze(reversed_source, keys=["id"], sequence_by=["version", "_ingested_at"])
    assert first.exceptAll(second).isEmpty()
    assert second.exceptAll(first).isEmpty()


@pytest.mark.parametrize(
    ("keys", "sequence_by", "message"),
    [
        ([], ["updated_at"], "keys"),
        (["customer_id", "customer_id"], ["updated_at"], "keys"),
        (["missing"], ["updated_at"], "missing"),
        (["customer_id"], [], "sequence_by"),
        (["customer_id"], ["updated_at", "updated_at"], "sequence_by"),
        (["customer_id"], ["missing"], "missing"),
    ],
)
def test_prepare_bronze_requires_valid_columns(
    spark: SparkSession, keys: list[str], sequence_by: list[str], message: str
) -> None:
    df = spark.createDataFrame([], _SCHEMA)
    with pytest.raises(ValueError, match=message):
        prepare_bronze(df, keys=keys, sequence_by=sequence_by)


@pytest.mark.parametrize("column", ["Customer ID", "Updated At", "_ingested_at"])
def test_prepare_bronze_rejects_null_keys_or_sequence(spark: SparkSession, column: str) -> None:
    df = spark.createDataFrame([("1", "Alice", _LATER, _LATER, "run")], _SCHEMA).withColumn(column, F.lit(None))
    with pytest.raises(ValueError, match="null"):
        prepare_bronze(df, keys=["customer_id"], sequence_by=["updated_at", "_ingested_at"])


def test_prepare_bronze_supports_empty_input(spark: SparkSession) -> None:
    result = prepare_bronze(spark.createDataFrame([], _SCHEMA), keys=["customer_id"], sequence_by=["updated_at"])
    assert result.count() == 0
    assert "_record_hash" in result.columns
