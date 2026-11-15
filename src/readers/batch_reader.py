"""Read configured batch sources with explicit schemas and safe parser defaults."""

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql.types import StructType

from src.readers.csv_reader import read_csv
from src.writers.catalog_writer import qualified_table_name


def _validate_schema(frame: DataFrame, expected: StructType) -> DataFrame:
    actual_fields = [(field.name, field.dataType) for field in frame.schema]
    expected_fields = [(field.name, field.dataType) for field in expected]
    if actual_fields != expected_fields:
        raise ValueError("Source columns and types do not match the configured schema.")
    return frame


def _jdbc_options(schema: StructType, options: dict[str, str]) -> dict[str, str]:
    if not options.get("url"):
        raise ValueError("JDBC reads require a url option.")
    if bool(options.get("dbtable")) == bool(options.get("query")):
        raise ValueError("JDBC reads require exactly one of dbtable or query.")
    if "customschema" in options:
        raise ValueError("Set the JDBC schema through schema, not the customSchema option.")
    # JDBC does not support DataFrameReader.schema(). Escape field identifiers;
    # query/dbtable options pass directly to Spark without rewriting SQL text.
    columns = [f"`{field.name.replace('`', '``')}` {field.dataType.simpleString()}" for field in schema]
    return {**options, "customschema": ", ".join(columns)}


def _read_provider(
    spark: SparkSession,
    provider: str,
    schema: StructType,
    path: str | None,
    options: dict[str, str],
) -> DataFrame:
    if path is not None and (not isinstance(path, str) or not path.strip()):
        raise ValueError("Source path must be a nonempty string.")
    if path is None and provider.lower() in {"csv", "json", "parquet", "delta"}:
        raise ValueError("File reads require a nonempty path.")
    if provider.lower() == "csv" and path is not None:
        return read_csv(spark, path, schema, options=options)
    if provider.lower() == "delta":
        # Delta owns its persisted schema and rejects a user-specified read schema.
        return _validate_schema(spark.read.format(provider).options(**options).load(path), schema)
    if provider.lower() == "json":
        options = {"mode": "FAILFAST", **options}
    reader = spark.read.format(provider).schema(schema).options(**options)
    return reader.load(path) if path is not None else reader.load()


def read_batch(
    spark: SparkSession,
    *,
    format: str,
    schema: StructType,
    path: str | None = None,
    table: str | None = None,
    options: dict[str, str] | None = None,
) -> DataFrame:
    """Read files, JDBC, a catalog table, or a registered Spark datasource.

    Parameters
    ----------
    spark : SparkSession
        Active Spark session.
    format : str
        Spark provider, such as csv, json, parquet, jdbc, or delta. Registered
        custom providers use the same explicit-schema reader interface.
    schema : StructType
        Nonempty expected schema. Stored schemas are checked by column order,
        names, and types; top-level nullability may differ.
    path : str, optional
        Source path, required for files. Custom providers may use options only.
    table : str, optional
        Three-part Unity Catalog name; supported with format delta.
    options : dict[str, str], optional
        Spark options. JDBC requires url and exactly one of dbtable/query,
        with neither path nor table. Credentials must be resolved at runtime.

    Returns
    -------
    DataFrame
        Batch data with the configured columns and types.

    Raises
    ------
    ValueError
        If source selection or the configured schema is invalid.
    """
    if not isinstance(schema, StructType) or not schema.fields:
        raise ValueError("A nonempty StructType schema is required.")
    if not isinstance(format, str) or not format.strip():
        raise ValueError("A nonempty Spark source format is required.")
    provider = format.strip()
    source_format = provider.lower()
    reader_options = {key.lower(): value for key, value in (options or {}).items()}
    if "path" in reader_options:
        raise ValueError("Set the source path through path, not reader options.")

    if table is not None:
        if path is not None or source_format != "delta" or reader_options:
            raise ValueError("Catalog reads require format delta, a table, and no path or options.")
        return _validate_schema(spark.table(qualified_table_name(table)), schema)

    if source_format == "jdbc":
        if path is not None:
            raise ValueError("JDBC reads use options rather than path.")
        frame = spark.read.format(provider).options(**_jdbc_options(schema, reader_options)).load()
        return _validate_schema(frame, schema)

    return _read_provider(spark, provider, schema, path, reader_options)
