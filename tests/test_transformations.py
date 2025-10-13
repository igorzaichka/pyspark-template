"""Tests for src.transformations.example."""

from pyspark.sql import SparkSession
from pyspark.sql.types import StringType, StructField, StructType

from src.transformations.example import (
    add_ingestion_timestamp,
    filter_active_records,
    normalize_column_names,
)

_STATUS_SCHEMA = StructType(
    [
        StructField("id", StringType(), nullable=False),
        StructField("status", StringType(), nullable=True),
    ]
)


def test_filter_active_records_keeps_active(spark: SparkSession) -> None:
    """filter_active_records returns only rows with status='active'."""
    df = spark.createDataFrame([("1", "active"), ("2", "inactive"), ("3", "active")], _STATUS_SCHEMA)
    result = filter_active_records(df)
    assert result.count() == 2


def test_filter_active_records_excludes_others(spark: SparkSession) -> None:
    """filter_active_records excludes all non-active rows."""
    df = spark.createDataFrame([("1", "active"), ("2", "inactive"), ("3", "active")], _STATUS_SCHEMA)
    result = filter_active_records(df)
    assert result.filter("status != 'active'").count() == 0


def test_filter_active_records_custom_column(spark: SparkSession) -> None:
    """filter_active_records supports a custom status column name."""
    schema = StructType([StructField("id", StringType()), StructField("state", StringType())])
    df = spark.createDataFrame([("1", "active"), ("2", "pending")], schema)
    result = filter_active_records(df, status_col="state")
    assert result.count() == 1


def test_add_ingestion_timestamp_adds_column(spark: SparkSession) -> None:
    """add_ingestion_timestamp appends the expected column."""
    df = spark.createDataFrame([(1,), (2,)], ["id"])
    result = add_ingestion_timestamp(df)
    assert "ingested_at" in result.columns


def test_add_ingestion_timestamp_no_nulls(spark: SparkSession) -> None:
    """add_ingestion_timestamp produces no null values."""
    df = spark.createDataFrame([(1,), (2,)], ["id"])
    result = add_ingestion_timestamp(df)
    assert result.filter("ingested_at IS NULL").count() == 0


def test_add_ingestion_timestamp_custom_name(spark: SparkSession) -> None:
    """add_ingestion_timestamp respects a custom column name."""
    df = spark.createDataFrame([(1,), (2,)], ["id"])
    result = add_ingestion_timestamp(df, col_name="loaded_at")
    assert "loaded_at" in result.columns


def test_normalize_column_names_lowercases(spark: SparkSession) -> None:
    """normalize_column_names converts headers to lowercase snake_case."""
    df = spark.createDataFrame([(1, "a")], ["First Name", "Last Name"])
    result = normalize_column_names(df)
    assert result.columns == ["first_name", "last_name"]


def test_normalize_column_names_already_normal(spark: SparkSession) -> None:
    """normalize_column_names is idempotent on already-normalised columns."""
    df = spark.createDataFrame([(1,)], ["id"])
    result = normalize_column_names(df)
    assert result.columns == ["id"]
