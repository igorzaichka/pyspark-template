"""Write and merge managed Delta tables through Unity Catalog identifiers."""

import logging
import re
from functools import reduce
from operator import or_

from delta.tables import DeltaTable
from pyspark.sql import Column, DataFrame, SparkSession
from pyspark.sql import functions as F

logger = logging.getLogger(__name__)


def qualified_table_name(name: str) -> str:
    """Validate and quote a three-part lowercase Unity Catalog table name.

    Parameters
    ----------
    name : str
        Catalog, schema, and table separated by dots. Each part must start
        with a lowercase letter and contain lowercase letters, digits, or _.

    Returns
    -------
    str
        Backtick-quoted catalog, schema, and table identifier.

    Raises
    ------
    ValueError
        If the identifier is not a three-part lowercase snake_case name.
    """
    parts = name.split(".")
    if len(parts) != 3 or any(re.fullmatch(r"[a-z][a-z0-9_]*", part) is None for part in parts):
        raise ValueError("Table name must have three lowercase snake_case parts: catalog.schema.table.")
    return ".".join(f"`{part}`" for part in parts)


def _quoted_column(name: str, alias: str | None = None) -> Column:
    quoted = f"`{name.replace('`', '``')}`"
    return F.col(f"{alias}.{quoted}" if alias else quoted)


def _sql_literal(value: str) -> str:
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _validate_columns(source: DataFrame, columns: list[str], label: str) -> None:
    if not columns or len(columns) != len(set(columns)):
        raise ValueError(f"{label} must contain nonempty, unique column names.")
    if any(not column or column not in source.columns for column in columns):
        raise ValueError(f"{label} contains missing or empty source columns.")
    if len(source.columns) != len(set(source.columns)):
        raise ValueError("Source contains duplicate column names.")


def _validate_source_keys(source: DataFrame, keys: list[str]) -> None:
    _validate_columns(source, keys, "Merge keys")
    null_key = reduce(or_, (_quoted_column(key).isNull() for key in keys))
    if source.filter(null_key).limit(1).count():
        raise ValueError("Source contains null merge keys.")
    grouped_keys = [_quoted_column(key).alias(f"_merge_key_{index}") for index, key in enumerate(keys)]
    duplicates = source.groupBy(*grouped_keys).count()
    if duplicates.filter(F.col("count") > 1).limit(1).count():
        raise ValueError("Source contains duplicate merge keys; deduplicate before merging.")


def write_catalog(
    df: DataFrame,
    table: str,
    *,
    mode: str = "append",
    cluster_by: list[str] | None = None,
    append_only: bool = False,
) -> None:
    """Write a managed Delta table by its three-part catalog name.

    Parameters
    ----------
    df : DataFrame
        Rows to write.
    table : str
        Destination catalog.schema.table identifier.
    mode : str, default 'append'
        Append rows or overwrite the table and its schema.
    cluster_by : list[str], optional
        Existing columns for liquid clustering.
    append_only : bool, default False
        Enforce Delta append-only history for raw tables.

    Raises
    ------
    ValueError
        If the table, mode, or clustering columns are invalid.
    """
    target = qualified_table_name(table)
    if mode not in {"append", "overwrite"}:
        raise ValueError("Catalog write mode must be append or overwrite.")
    if append_only and mode != "append":
        raise ValueError("Append-only tables require append mode.")
    if append_only and df.sparkSession.catalog.tableExists(target):
        details = DeltaTable.forName(df.sparkSession, target).detail().select("properties").first()
        if details is None or details["properties"].get("delta.appendOnly") != "true":
            raise ValueError("Existing raw tables must have delta.appendOnly=true before ingestion.")
    if cluster_by is not None:
        _validate_columns(df, cluster_by, "Clustering columns")
    if cluster_by:
        columns = ", ".join(f"`{column.replace('`', '``')}`" for column in cluster_by)
        properties = [
            "'delta.columnMapping.mode' = 'name'",
            f"'delta.dataSkippingStatsColumns' = {_sql_literal(columns)}",
        ]
        if append_only:
            properties.append("'delta.appendOnly' = 'true'")
        # Delta's builder rejects three-part names on local Spark; DDL supports
        # both the session catalog and Unity Catalog without changing identifiers.
        df.sparkSession.sql(
            f"CREATE TABLE IF NOT EXISTS {target} ({df.schema.toDDL()}) USING DELTA "
            f"CLUSTER BY ({columns}) TBLPROPERTIES ({', '.join(properties)})"
        )
    writer = df.write.format("delta").mode(mode).option("delta.columnMapping.mode", "name")
    if append_only:
        writer = writer.option("delta.appendOnly", "true")
    if mode == "overwrite":
        writer = writer.option("overwriteSchema", "true")
    logger.info("Writing Delta catalog table %s (mode=%s)", target, mode)
    writer.saveAsTable(target)


def merge_catalog(
    spark: SparkSession,
    source: DataFrame,
    table: str,
    *,
    keys: list[str],
    sequence_by: list[str] | None = None,
) -> None:
    """Upsert unique non-null source keys into a managed Delta catalog table.

    Parameters
    ----------
    spark : SparkSession
        Active Spark session.
    source : DataFrame
        Incoming rows. Null or duplicate keys fail before any write.
    table : str
        Destination catalog.schema.table identifier.
    keys : list[str]
        Nonempty unique key columns present in source and target.
    sequence_by : list[str], optional
        Columns compared lexicographically, in priority order. Only strictly
        newer rows update existing keys. Null values sort before non-null
        values, matching Spark's ascending struct ordering.

    Notes
    -----
    A missing table is created with errorifexists so concurrent creation cannot
    overwrite an existing table. A concurrent creator may cause a safe failure;
    the caller can retry the batch. Without sequence_by, matching rows update.

    Raises
    ------
    ValueError
        If identifiers, keys, sequence columns, or source key values are invalid.
    """
    target_name = qualified_table_name(table)
    _validate_source_keys(source, keys)
    if sequence_by is not None:
        _validate_columns(source, sequence_by, "Sequence columns")
    if not spark.catalog.tableExists(target_name):
        logger.info("Creating Delta catalog table %s", target_name)
        (
            source.write.format("delta")
            .mode("errorifexists")
            .option("delta.columnMapping.mode", "name")
            .saveAsTable(target_name)
        )
        return

    target = DeltaTable.forName(spark, target_name)
    target_frame = target.toDF()
    _validate_columns(target_frame, keys, "Target merge keys")
    condition = reduce(
        lambda left, right: left & right,
        (_quoted_column(key, "target") == _quoted_column(key, "source") for key in keys),
    )
    update_condition = None
    if sequence_by:
        _validate_columns(target_frame, sequence_by, "Target sequence columns")
        incoming = F.struct(*[_quoted_column(column, "source") for column in sequence_by])
        existing = F.struct(*[_quoted_column(column, "target") for column in sequence_by])
        update_condition = incoming > existing
    logger.info("Merging Delta catalog table %s on keys %s", target_name, keys)
    (
        target.alias("target")
        .merge(source.alias("source"), condition)
        .whenMatchedUpdateAll(condition=update_condition)
        .whenNotMatchedInsertAll()
        .execute()
    )
