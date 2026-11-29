"""Behavior tests for configured batch reads."""

from pathlib import Path
from unittest.mock import MagicMock

import pytest
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql.types import IntegerType, StringType, StructField, StructType

from src.readers.batch_reader import read_batch

_SCHEMA = StructType([StructField("id", IntegerType()), StructField("name", StringType())])


def _mock_session() -> tuple[MagicMock, MagicMock, MagicMock]:
    session = MagicMock(spec=SparkSession)
    reader = session.read
    reader.format.return_value = reader
    reader.schema.return_value = reader
    reader.options.return_value = reader
    frame = MagicMock(spec=DataFrame)
    frame.schema = _SCHEMA
    reader.load.return_value = frame
    reader.csv.return_value = frame
    session.table.return_value = frame
    return session, reader, frame


def test_csv_keeps_explicit_schema_and_safe_defaults() -> None:
    session, reader, frame = _mock_session()
    assert read_batch(session, format="csv", schema=_SCHEMA, path="/input", options={"SEP": "|"}) is frame
    reader.schema.assert_called_once_with(_SCHEMA)
    options = reader.options.call_args.kwargs
    assert options["header"] == "true"
    assert options["mode"] == "FAILFAST"
    assert options["inferSchema"] == "false"
    assert options["enforceSchema"] == "false"
    assert options["sep"] == "|"
    reader.csv.assert_called_once_with("/input")


@pytest.mark.parametrize("provider", ["json", "parquet", "registered_source", "com.example.CustomProvider"])
def test_file_and_registered_providers_receive_schema(provider: str) -> None:
    session, reader, frame = _mock_session()
    assert read_batch(session, format=provider, schema=_SCHEMA, path="/input") is frame
    reader.format.assert_called_once_with(provider)
    reader.schema.assert_called_once_with(_SCHEMA)
    reader.load.assert_called_once_with("/input")
    if provider == "json":
        assert reader.options.call_args.kwargs["mode"] == "FAILFAST"


def test_registered_provider_can_use_options_without_a_path() -> None:
    session, reader, frame = _mock_session()
    assert read_batch(session, format="registered_source", schema=_SCHEMA, options={"endpoint": "orders"}) is frame
    reader.schema.assert_called_once_with(_SCHEMA)
    reader.options.assert_called_once_with(endpoint="orders")
    reader.load.assert_called_once_with()


def test_jdbc_uses_custom_schema_and_preserves_query_text() -> None:
    session, reader, frame = _mock_session()
    query = "SELECT id, name FROM source_table WHERE name = 'a;--'"
    options = {"URL": "jdbc:test", "query": query}
    assert read_batch(session, format="jdbc", schema=_SCHEMA, options=options) is frame
    reader.schema.assert_not_called()
    reader.load.assert_called_once_with()
    assert reader.options.call_args.kwargs == {
        "url": "jdbc:test",
        "query": query,
        "customschema": "`id` int, `name` string",
    }
    assert options == {"URL": "jdbc:test", "query": query}


def test_jdbc_accepts_dbtable_and_quotes_schema_identifiers() -> None:
    session, reader, frame = _mock_session()
    schema = StructType([StructField("unusual`name", IntegerType())])
    frame.schema = schema
    read_batch(session, format="jdbc", schema=schema, options={"url": "jdbc:test", "dbtable": "orders"})
    assert reader.options.call_args.kwargs["customschema"] == "`unusual``name` int"


@pytest.mark.parametrize(
    "options",
    [
        {"dbtable": "orders"},
        {"url": "jdbc:test"},
        {"url": "jdbc:test", "dbtable": "orders", "query": "SELECT 1"},
        {"url": "jdbc:test", "dbtable": "orders", "customSchema": "id int"},
    ],
)
def test_invalid_jdbc_selection_fails_before_io(options: dict[str, str]) -> None:
    session, reader, _ = _mock_session()
    with pytest.raises(ValueError):
        read_batch(session, format="jdbc", schema=_SCHEMA, options=options)
    reader.load.assert_not_called()


def test_catalog_reads_use_the_table_api() -> None:
    session, reader, frame = _mock_session()
    assert read_batch(session, format="delta", schema=_SCHEMA, table="dev.raw.orders") is frame
    session.table.assert_called_once_with("`dev`.`raw`.`orders`")
    reader.load.assert_not_called()


def test_delta_reads_validate_persisted_schema_without_reader_schema() -> None:
    session, reader, frame = _mock_session()
    assert read_batch(session, format="delta", schema=_SCHEMA, path="/delta") is frame
    reader.schema.assert_not_called()
    reader.load.assert_called_once_with("/delta")


@pytest.mark.parametrize("provider", ["delta", "jdbc"])
def test_persisted_source_schema_mismatch_fails(provider: str) -> None:
    session, _, frame = _mock_session()
    frame.schema = StructType([StructField("id", StringType()), StructField("name", StringType())])
    with pytest.raises(ValueError, match="configured schema"):
        if provider == "jdbc":
            read_batch(session, format=provider, schema=_SCHEMA, options={"url": "jdbc:test", "dbtable": "orders"})
        else:
            read_batch(session, format=provider, schema=_SCHEMA, path="/input")


def test_catalog_rejects_unexpected_columns() -> None:
    session, _, frame = _mock_session()
    frame.schema = StructType([*_SCHEMA.fields, StructField("extra", StringType())])
    with pytest.raises(ValueError, match="configured schema"):
        read_batch(session, format="delta", schema=_SCHEMA, table="dev.raw.orders")


@pytest.mark.parametrize(
    ("provider", "path", "table", "options"),
    [
        ("", "/input", None, None),
        ("   ", "/input", None, None),
        ("csv", None, None, None),
        ("json", " ", None, None),
        ("delta", "/input", "dev.raw.orders", None),
        ("csv", None, "dev.raw.orders", None),
        ("delta", None, "dev.raw.orders", {"versionAsOf": "1"}),
        ("jdbc", "/input", None, {"url": "jdbc:test", "dbtable": "orders"}),
        ("parquet", "/input", None, {"PATH": "/another"}),
    ],
)
def test_invalid_source_selection_fails_before_io(
    provider: str, path: str | None, table: str | None, options: dict[str, str] | None
) -> None:
    session, reader, _ = _mock_session()
    with pytest.raises(ValueError):
        read_batch(session, format=provider, schema=_SCHEMA, path=path, table=table, options=options)
    session.table.assert_not_called()
    reader.load.assert_not_called()
    reader.csv.assert_not_called()


def test_empty_schema_fails_before_io() -> None:
    session, reader, _ = _mock_session()
    with pytest.raises(ValueError, match="nonempty StructType"):
        read_batch(session, format="json", schema=StructType(), path="/input")
    reader.load.assert_not_called()


@pytest.mark.parametrize("provider", ["csv", "json", "parquet"])
def test_file_read_uses_configured_types(spark: SparkSession, tmp_path: Path, provider: str) -> None:
    path = tmp_path / f"input.{provider}"
    if provider == "csv":
        path.write_text("id,name\n1,Alice\n", encoding="utf-8")
    elif provider == "json":
        path.write_text('{"id": 1, "name": "Alice"}\n', encoding="utf-8")
    else:
        spark.createDataFrame([(1, "Alice")], _SCHEMA).write.parquet(str(path))
    frame = read_batch(spark, format=provider, schema=_SCHEMA, path=str(path))
    assert frame.schema == _SCHEMA
    assert frame.filter((frame.id == 1) & (frame.name == "Alice")).count() == 1
