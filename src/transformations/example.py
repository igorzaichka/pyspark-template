"""Example DataFrame transformations demonstrating PySpark patterns.

Rules enforced here:
- Use DataFrame / Column API only — no RDDs, no UDFs.
- Accept and return ``DataFrame``; keep functions pure and side-effect-free.
- Name functions after the business intent, not the Spark operation.
"""

import logging

from pyspark.sql import DataFrame
from pyspark.sql import functions as F

logger = logging.getLogger(__name__)


def filter_active_records(df: DataFrame, status_col: str = "status") -> DataFrame:
    """Return only rows where *status_col* equals ``'active'``.

    Parameters
    ----------
    df : DataFrame
        Input DataFrame containing a status column.
    status_col : str
        Name of the column holding the record status.

    Returns
    -------
    DataFrame
        Filtered DataFrame with only active records.
    """
    logger.debug("Filtering active records on column '%s'", status_col)
    return df.filter(F.col(status_col) == "active")


def add_ingestion_timestamp(df: DataFrame, col_name: str = "ingested_at") -> DataFrame:
    """Append a UTC ingestion timestamp column for lineage tracking.

    Parameters
    ----------
    df : DataFrame
        Input DataFrame.
    col_name : str
        Name of the new timestamp column.

    Returns
    -------
    DataFrame
        DataFrame with *col_name* added as a ``TimestampType`` column.
    """
    return df.withColumn(col_name, F.current_timestamp())


def normalize_column_names(df: DataFrame) -> DataFrame:
    """Rename all columns to lowercase with spaces replaced by underscores.

    Avoids column-name issues across Parquet, Delta, and SQL.

    Parameters
    ----------
    df : DataFrame
        Input DataFrame with arbitrary column names.

    Returns
    -------
    DataFrame
        DataFrame with normalised column names.
    """
    renamed = {col: col.strip().lower().replace(" ", "_") for col in df.columns}
    logger.debug("Normalising column names: %s", renamed)
    for original, normalised in renamed.items():
        if original != normalised:
            df = df.withColumnRenamed(original, normalised)
    return df
