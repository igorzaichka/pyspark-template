"""Tests for src.writers.delta_writer."""

import tempfile

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql.types import IntegerType, StringType, StructField, StructType

from src.writers.delta_writer import merge_delta, write_delta

_SCHEMA = StructType(
    [
        StructField("id", IntegerType(), nullable=False),
        StructField("name", StringType(), nullable=False),
        StructField("status", StringType(), nullable=True),
    ]
)


def _make_df(spark: SparkSession, rows: list[tuple]) -> DataFrame:
    return spark.createDataFrame(rows, schema=_SCHEMA)


def test_write_delta_append(spark: SparkSession) -> None:
    """write_delta in append mode writes all rows to a new Delta table."""
    with tempfile.TemporaryDirectory() as tmpdir:
        df = _make_df(spark, [(1, "Alice", "active"), (2, "Bob", "inactive")])
        write_delta(df, tmpdir, mode="append")
        result = spark.read.format("delta").load(tmpdir)
        assert result.count() == 2


def test_write_delta_overwrite(spark: SparkSession) -> None:
    """write_delta in overwrite mode replaces existing Delta table contents."""
    with tempfile.TemporaryDirectory() as tmpdir:
        df_initial = _make_df(spark, [(1, "Alice", "active"), (2, "Bob", "inactive")])
        write_delta(df_initial, tmpdir, mode="overwrite")

        df_replacement = _make_df(spark, [(3, "Charlie", "active")])
        write_delta(df_replacement, tmpdir, mode="overwrite")

        result = spark.read.format("delta").load(tmpdir)
        assert result.count() == 1
        assert result.collect()[0]["name"] == "Charlie"


def test_write_delta_invalid_mode(spark: SparkSession) -> None:
    """write_delta raises ValueError for unsupported write modes."""
    with tempfile.TemporaryDirectory() as tmpdir:
        df = _make_df(spark, [(1, "Alice", "active")])
        try:
            write_delta(df, tmpdir, mode="upsert")
            assert False, "Expected ValueError"  # noqa: B011
        except ValueError as exc:
            assert "upsert" in str(exc)


def test_merge_delta_bootstrap(spark: SparkSession) -> None:
    """merge_delta creates a new Delta table when the target does not exist."""
    with tempfile.TemporaryDirectory() as tmpdir:
        target = f"{tmpdir}/employees"
        source = _make_df(spark, [(1, "Alice", "active")])
        merge_delta(spark, source, target, merge_keys=["id"])

        result = spark.read.format("delta").load(target)
        assert result.count() == 1


def test_merge_delta_updates_existing(spark: SparkSession) -> None:
    """merge_delta updates matching rows and inserts new ones."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Seed the target
        initial = _make_df(spark, [(1, "Alice", "active"), (2, "Bob", "active")])
        write_delta(initial, tmpdir, mode="overwrite")

        # Merge: update id=1, insert id=3
        updates = _make_df(spark, [(1, "Alice", "inactive"), (3, "Charlie", "active")])
        merge_delta(spark, updates, tmpdir, merge_keys=["id"])

        result = spark.read.format("delta").load(tmpdir)
        assert result.count() == 3

        alice_status = result.filter("id = 1").select("status").collect()[0][0]
        assert alice_status == "inactive"


def test_merge_delta_selective_update_columns(spark: SparkSession) -> None:
    """merge_delta updates only specified columns when update_columns is provided."""
    with tempfile.TemporaryDirectory() as tmpdir:
        initial = _make_df(spark, [(1, "Alice", "active")])
        write_delta(initial, tmpdir, mode="overwrite")

        updates = _make_df(spark, [(1, "Alice-Updated", "inactive")])
        merge_delta(spark, updates, tmpdir, merge_keys=["id"], update_columns=["status"])

        result = spark.read.format("delta").load(tmpdir)
        row = result.filter("id = 1").collect()[0]
        # name should remain unchanged; only status was targeted
        assert row["name"] == "Alice"
        assert row["status"] == "inactive"
