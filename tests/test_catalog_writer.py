"""Behavior tests for managed catalog Delta writes and merges."""

from collections.abc import Generator
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql.types import IntegerType, StringType, StructField, StructType

from src.writers.catalog_writer import merge_catalog, qualified_table_name, write_catalog

_SCHEMA = StructType(
    [
        StructField("id", IntegerType()),
        StructField("version", IntegerType()),
        StructField("sequence", IntegerType()),
        StructField("value", StringType()),
    ]
)


@pytest.fixture
def catalog_table(spark: SparkSession) -> Generator[str, None, None]:
    table = f"spark_catalog.default.catalog_writer_{uuid4().hex}"
    yield table
    spark.sql(f"DROP TABLE IF EXISTS {qualified_table_name(table)}")


def test_catalog_name_is_quoted() -> None:
    assert qualified_table_name("dev_catalog.silver.order_items") == "`dev_catalog`.`silver`.`order_items`"


@pytest.mark.parametrize(
    "name", ["orders", "raw.orders", "Dev.raw.orders", "dev..orders", "dev.raw.orders;drop", "a.b.`c`"]
)
def test_invalid_catalog_names_are_rejected(name: str) -> None:
    with pytest.raises(ValueError, match="three lowercase snake_case"):
        qualified_table_name(name)


def _mock_writer() -> tuple[MagicMock, MagicMock]:
    frame = MagicMock(spec=DataFrame)
    frame.columns = ["id", "value"]
    writer = frame.write
    writer.format.return_value = writer
    writer.mode.return_value = writer
    writer.option.return_value = writer
    writer.clusterBy.return_value = writer
    return frame, writer


@pytest.mark.parametrize("mode", ["append", "overwrite"])
def test_write_uses_delta_save_as_table_and_column_mapping(mode: str) -> None:
    frame, writer = _mock_writer()
    write_catalog(frame, "dev.silver.orders", mode=mode)
    writer.format.assert_called_once_with("delta")
    writer.mode.assert_called_once_with(mode)
    writer.option.assert_any_call("delta.columnMapping.mode", "name")
    if mode == "overwrite":
        writer.option.assert_any_call("overwriteSchema", "true")
    writer.saveAsTable.assert_called_once_with("`dev`.`silver`.`orders`")
    writer.save.assert_not_called()


@pytest.mark.parametrize("mode", ["upsert", "ignore", "errorifexists"])
def test_invalid_write_modes_fail_before_io(mode: str) -> None:
    frame, writer = _mock_writer()
    with pytest.raises(ValueError, match="append or overwrite"):
        write_catalog(frame, "dev.silver.orders", mode=mode)
    writer.saveAsTable.assert_not_called()


def test_raw_table_enforces_append_only() -> None:
    frame, writer = _mock_writer()
    frame.sparkSession.catalog.tableExists.return_value = False
    write_catalog(frame, "raw.crm.customers", append_only=True)
    writer.option.assert_any_call("delta.appendOnly", "true")


def test_existing_raw_table_must_already_enforce_append_only() -> None:
    frame, writer = _mock_writer()
    frame.sparkSession.catalog.tableExists.return_value = True
    with patch("src.writers.catalog_writer.DeltaTable.forName") as target:
        target.return_value.detail.return_value.select.return_value.first.return_value = {"properties": {}}
        with pytest.raises(ValueError, match="delta.appendOnly=true"):
            write_catalog(frame, "raw.crm.customers", append_only=True)
    writer.saveAsTable.assert_not_called()


def test_append_only_rejects_overwrite() -> None:
    frame, writer = _mock_writer()
    with pytest.raises(ValueError, match="Append-only"):
        write_catalog(frame, "raw.crm.customers", mode="overwrite", append_only=True)
    writer.saveAsTable.assert_not_called()


@pytest.mark.parametrize("columns", [[], ["missing"], ["id", "id"]])
def test_invalid_clustering_columns_fail_before_io(columns: list[str]) -> None:
    frame, writer = _mock_writer()
    with pytest.raises(ValueError, match="Clustering columns"):
        write_catalog(frame, "dev.silver.orders", cluster_by=columns)
    writer.saveAsTable.assert_not_called()


@pytest.mark.parametrize("keys", [[], ["missing"], ["id", "id"]])
def test_invalid_merge_keys_fail_before_io(keys: list[str]) -> None:
    frame, writer = _mock_writer()
    session = MagicMock(spec=SparkSession)
    with pytest.raises(ValueError, match="Merge keys"):
        merge_catalog(session, frame, "dev.silver.orders", keys=keys)
    session.catalog.tableExists.assert_not_called()
    writer.saveAsTable.assert_not_called()


@pytest.mark.parametrize("rows", [[(None, 1, 1, "null")], [(1, 1, 1, "one"), (1, 2, 2, "two")]])
def test_null_and_duplicate_source_keys_fail_before_io(spark: SparkSession, rows: list[tuple]) -> None:
    frame = spark.createDataFrame(rows, _SCHEMA)
    session = MagicMock(spec=SparkSession)
    with pytest.raises(ValueError, match="null merge keys|duplicate merge keys"):
        merge_catalog(session, frame, "dev.silver.orders", keys=["id"])
    session.catalog.tableExists.assert_not_called()


def test_duplicate_key_validation_handles_a_column_named_count(spark: SparkSession) -> None:
    source = spark.createDataFrame([(1,), (1,)], "count INT")
    with pytest.raises(ValueError, match="duplicate merge keys"):
        merge_catalog(MagicMock(spec=SparkSession), source, "dev.raw.orders", keys=["count"])


def test_write_overwrites_schema_and_reads_from_catalog(spark: SparkSession, catalog_table: str) -> None:
    write_catalog(spark.createDataFrame([(1, "first")], "id INT, value STRING"), catalog_table)
    write_catalog(spark.createDataFrame([(2, 3)], "id INT, amount INT"), catalog_table, mode="overwrite")
    result = spark.table(catalog_table)
    assert result.columns == ["id", "amount"]
    assert result.filter("id = 2 AND amount = 3").count() == 1


def test_raw_catalog_table_has_liquid_clustering_and_append_only(spark: SparkSession, catalog_table: str) -> None:
    from delta.tables import DeltaTable

    frame = spark.createDataFrame([(1, "payload")], "id INT, value STRING")
    write_catalog(frame, catalog_table, cluster_by=["id"], append_only=True)
    details = DeltaTable.forName(spark, catalog_table).detail().first()
    assert details is not None
    assert details["clusteringColumns"] == ["id"]
    assert details["properties"]["delta.appendOnly"] == "true"
    assert spark.table(catalog_table).count() == 1


def test_merge_bootstraps_and_preserves_newer_rows(spark: SparkSession, catalog_table: str) -> None:
    initial = spark.createDataFrame([(1, 2, 10, "current"), (2, 1, 10, "previous")], _SCHEMA)
    merge_catalog(spark, initial, catalog_table, keys=["id"], sequence_by=["version", "sequence"])
    updates = spark.createDataFrame([(1, 1, 999, "stale"), (2, 1, 11, "newer"), (3, 1, 1, "inserted")], _SCHEMA)
    merge_catalog(spark, updates, catalog_table, keys=["id"], sequence_by=["version", "sequence"])
    equal_sequence = spark.createDataFrame([(2, 1, 11, "changed_replay")], _SCHEMA)
    merge_catalog(spark, equal_sequence, catalog_table, keys=["id"], sequence_by=["version", "sequence"])
    result = spark.table(catalog_table)
    assert result.count() == 3
    assert result.filter("id = 1 AND value = 'current'").count() == 1
    assert result.filter("id = 2 AND value = 'newer'").count() == 1
    assert result.filter("id = 3 AND value = 'inserted'").count() == 1


def test_merge_without_sequence_updates_control_rows(spark: SparkSession, catalog_table: str) -> None:
    initial = spark.createDataFrame([(1, "before")], "id INT, state STRING")
    merge_catalog(spark, initial, catalog_table, keys=["id"])
    update = spark.createDataFrame([(1, "after")], "id INT, state STRING")
    merge_catalog(spark, update, catalog_table, keys=["id"])
    assert spark.table(catalog_table).filter("id = 1 AND state = 'after'").count() == 1
