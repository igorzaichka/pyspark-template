"""SparkSession factory for local and Databricks environments."""

import logging
import os
from typing import Optional

from delta import configure_spark_with_delta_pip
from pyspark.sql import SparkSession

logger = logging.getLogger(__name__)


def create_spark_session(
    app_name: str = "pyspark-template",
    config_overrides: Optional[dict[str, str]] = None,
) -> SparkSession:
    """Create and return a configured SparkSession.

    On Databricks, returns the active session unchanged. Locally, builds a
    full-featured session with Delta Lake support and production-aligned Spark
    settings that mirror ``databricks.yml``.

    Parameters
    ----------
    app_name : str
        Application name displayed in the Spark UI.
    config_overrides : dict[str, str], optional
        Additional Spark configuration applied on top of the defaults.
        Useful for test-specific overrides such as
        ``{"spark.sql.shuffle.partitions": "2"}``.

    Returns
    -------
    SparkSession
        Configured Spark session.
    """
    if _is_databricks():
        logger.info("Databricks environment detected — reusing active SparkSession")
        active = SparkSession.getActiveSession()
        return active if active is not None else SparkSession.builder.appName(app_name).getOrCreate()

    logger.info("Local environment — creating SparkSession with Delta support")
    return _build_local_session(app_name, config_overrides or {})


def _is_databricks() -> bool:
    """Return True when running inside a Databricks cluster or Spark Connect context."""
    return bool(
        os.environ.get("DATABRICKS_RUNTIME_VERSION")
        or os.environ.get("SPARK_REMOTE")
        or os.environ.get("SPARK_CONNECT_MODE_ENABLED")
    )


def _build_local_session(app_name: str, config_overrides: dict[str, str]) -> SparkSession:
    """Build a local SparkSession with Delta Lake and production-parity settings."""
    builder = (
        SparkSession.builder.master("local[*]")
        .appName(app_name)
        # ── Core / Session ────────────────────────────────────────────────────
        .config("spark.sql.session.timeZone", "UTC")
        # ── Adaptive Query Execution ────────────────────────────────────────
        .config("spark.sql.adaptive.enabled", "true")
        .config("spark.sql.adaptive.coalescePartitions.enabled", "true")
        .config("spark.sql.adaptive.skewJoin.enabled", "true")
        # ── Timestamp / Calendar safety ─────────────────────────────────────
        .config("spark.sql.parquet.datetimeRebaseModeInRead", "CORRECTED")
        .config("spark.sql.parquet.datetimeRebaseModeInWrite", "CORRECTED")
        .config("spark.sql.avro.datetimeRebaseModeInWrite", "CORRECTED")
        .config("spark.sql.parquet.int96RebaseModeInRead", "CORRECTED")
        .config("spark.sql.parquet.int96RebaseModeInWrite", "CORRECTED")
        # ── Decimal precision ────────────────────────────────────────────────
        .config("spark.sql.decimalOperations.allowPrecisionLoss", "false")
        # ── Read optimisation ────────────────────────────────────────────────
        .config("spark.sql.execution.arrow.pyspark.enabled", "true")
        .config("spark.databricks.io.cache.enabled", "true")
        .config(
            "spark.databricks.adaptive.autoOptimizeShuffle.preshufflePartitionSizeInBytes",
            "16777216",
        )
        # ── Join optimisation ────────────────────────────────────────────────
        .config("spark.sql.join.preferSortMergeJoin", "false")
        .config("spark.sql.autoBroadcastJoinThreshold", "209715200")
        .config("spark.databricks.adaptive.autoBroadcastJoinThreshold", "209715200")
        # ── Write optimisation ───────────────────────────────────────────────
        .config("spark.databricks.delta.properties.defaults.autoOptimize.optimizeWrite", "true")
        .config("spark.databricks.delta.properties.defaults.clustering.auto", "linear")
        # ── Delta Lake table feature defaults ────────────────────────────────
        .config("spark.databricks.delta.properties.defaults.columnMapping.mode", "name")
        .config("spark.databricks.delta.properties.defaults.feature.clustering", "supported")
        .config("spark.databricks.delta.properties.defaults.enableRowTracking", "true")
        .config("spark.databricks.delta.properties.defaults.feature.domainMetadata", "supported")
        .config("spark.databricks.delta.properties.defaults.feature.timestampNtz", "supported")
        .config("spark.databricks.delta.properties.defaults.feature.v2Checkpoint", "supported")
        .config("spark.databricks.delta.properties.defaults.feature.allowColumnDefaults", "supported")
        # ── Delta Lake extensions ─────────────────────────────────────────────
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
    )

    for key, value in config_overrides.items():
        builder = builder.config(key, value)

    return configure_spark_with_delta_pip(builder).getOrCreate()
