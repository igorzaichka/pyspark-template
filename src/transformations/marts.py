"""Customer examples showing central SSOT and product mart ownership."""

from pyspark.sql import DataFrame
from pyspark.sql import functions as F


def customer_ssot(df: DataFrame) -> DataFrame:
    """Build the centrally owned silver customer contract without dropping rows.

    Parameters
    ----------
    df : DataFrame
        Bronze customer records with normalized names and source timestamps.

    Returns
    -------
    DataFrame
        Customer identity, trimmed name, uppercase country, status, and update
        timestamp. Central silver ownership keeps all source statuses available.
    """
    return df.select(
        "customer_id",
        F.trim(F.col("name")).alias("name"),
        F.upper(F.col("country")).alias("country"),
        "status",
        "updated_at",
    )


def customer_counts(df: DataFrame) -> DataFrame:
    """Count active customers by country as an explicitly product-owned gold rule.

    Parameters
    ----------
    df : DataFrame
        Bronze or silver customer records. A bronze source retains its existing
        country representation; silver applies the central country convention.

    Returns
    -------
    DataFrame
        Country and ``customer_count`` for active customers only. The active
        filter belongs to this example product, rather than the central SSOT.
    """
    return df.filter(F.col("status") == "active").groupBy("country").agg(F.count("*").alias("customer_count"))
