"""Tests for src.transformations.example."""

from unittest.mock import Mock

import pytest
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql.types import StringType, StructField, StructType

from src.transformations.example import (
    add_ingestion_timestamp,
    filter_active_records,
    normalize_column_name,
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


@pytest.mark.parametrize("columns", [["Customer ID", "customer_id"], ["ID", "ID"]])
def test_normalize_column_names_rejects_collisions(columns: list[str]) -> None:
    """Conflicting headers fail before ambiguous Spark column references occur."""
    df = Mock(spec=DataFrame)
    df.columns = columns
    with pytest.raises(ValueError, match="collision"):
        normalize_column_names(df)


@pytest.mark.parametrize("column", ["", "   ", "---"])
def test_normalize_column_names_rejects_empty_names(spark: SparkSession, column: str) -> None:
    df = spark.createDataFrame([(1,)], [column])
    with pytest.raises(ValueError, match="empty"):
        normalize_column_names(df)


def test_normalize_column_names_handles_punctuation_and_metadata(spark: SparkSession) -> None:
    df = spark.createDataFrame([(1, 2, 3, 4)], [" Customer--ID ", "Display.Name", "_ingested_at", "_run_id"])
    assert normalize_column_names(df).columns == ["customer_id", "display_name", "_ingested_at", "_run_id"]


@pytest.mark.parametrize(
    ("source", "normalized"),
    [("UpdatedAt", "updated_at"), ("HTTPStatus", "http_status"), (" _RUN_ID ", "_run_id")],
)
def test_normalize_column_name_supports_source_configuration(source: str, normalized: str) -> None:
    assert normalize_column_name(source) == normalized
