"""Delta Lake writer with append and merge (upsert) semantics.

Rules enforced here:
- Always write to Delta format for ACID guarantees and schema evolution.
- Use merge (upsert) when the target table may already contain records — this
  avoids producing duplicates on pipeline retries.
- Partition writes intentionally; never rely on Spark's default partitioning.
"""

import logging
from typing import Optional

from delta.tables import DeltaTable
from pyspark.sql import Column as SparkColumn
from pyspark.sql import DataFrame, SparkSession

logger = logging.getLogger(__name__)


def write_delta(
    df: DataFrame,
    path: str,
    mode: str = "append",
    partition_by: Optional[list[str]] = None,
) -> None:
    """Write a DataFrame to a Delta table at *path*.

    Parameters
    ----------
    df : DataFrame
        DataFrame to write.
    path : str
        Destination filesystem or Volume path. For named Unity Catalog tables,
        use ``src.writers.catalog_writer.write_catalog``.
    mode : str
        Write mode — ``"append"`` (default) or ``"overwrite"``.
        Use :func:`merge_delta` for upsert semantics.
    partition_by : list[str], optional
        Columns to partition the Delta table by. Choose low-cardinality
        columns (e.g. ``["year", "month"]``). Omit for small tables.

    Raises
    ------
    ValueError
        If *mode* is not ``"append"`` or ``"overwrite"``.
    """
    if mode not in {"append", "overwrite"}:
        raise ValueError(f"Invalid write mode '{mode}'. Use 'append' or 'overwrite'.")

    writer = df.write.format("delta").mode(mode)
    if partition_by:
        writer = writer.partitionBy(*partition_by)

    logger.info("Writing DataFrame to Delta path '%s' (mode=%s)", path, mode)
    writer.save(path)
    logger.info("Write complete: %s", path)


def merge_delta(
    spark: SparkSession,
    source: DataFrame,
    target_path: str,
    merge_keys: list[str],
    update_columns: Optional[list[str]] = None,
) -> None:
    """Upsert *source* into an existing Delta table at *target_path*.

    Rows matching on *merge_keys* are updated; unmatched rows are inserted.
    If the target table does not yet exist, the source is written as a new
    Delta table (bootstrap behaviour).

    Parameters
    ----------
    spark : SparkSession
        Active Spark session.
    source : DataFrame
        DataFrame containing new or updated records.
    target_path : str
        Filesystem or Volume path of the target Delta table. For catalog table
        identifiers, use ``src.writers.catalog_writer.merge_catalog``.
    merge_keys : list[str]
        Column names that uniquely identify a record across source and target
        (e.g. ``["id"]`` or ``["year", "employee_id"]``).
    update_columns : list[str], optional
        Columns to update when a match is found. Defaults to all columns in
        *source* when ``None``.

    Examples
    --------
    >>> merge_delta(
    ...     spark,
    ...     source=updated_employees,
    ...     target_path="/Volumes/main/landing/data/employees",
    ...     merge_keys=["id"],
    ... )
    """
    if not DeltaTable.isDeltaTable(spark, target_path):
        logger.info("Target '%s' does not exist — bootstrapping Delta table.", target_path)
        write_delta(source, target_path, mode="overwrite")
        return

    target = DeltaTable.forPath(spark, target_path)

    join_condition = " AND ".join(f"target.{k} = source.{k}" for k in merge_keys)

    columns_to_update = update_columns or source.columns
    update_expr: dict[str, str | SparkColumn] = {col: f"source.{col}" for col in columns_to_update}
    insert_expr: dict[str, str | SparkColumn] = {col: f"source.{col}" for col in source.columns}

    logger.info(
        "Merging into Delta path '%s' on keys %s",
        target_path,
        merge_keys,
    )
    (
        target.alias("target")
        .merge(source.alias("source"), join_condition)
        .whenMatchedUpdate(set=update_expr)
        .whenNotMatchedInsert(values=insert_expr)
        .execute()
    )
    logger.info("Merge complete: %s", target_path)
