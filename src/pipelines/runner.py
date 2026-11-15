"""Orchestrate single-writer raw/bronze stages and optional owned publications."""

import logging
from collections.abc import Callable
from datetime import datetime, timezone
from uuid import uuid4

from pyspark.sql import DataFrame, SparkSession

from src.pipelines.bronze import consolidate_bronze
from src.pipelines.checkpoints import CheckpointStore, DeltaCheckpointStore
from src.pipelines.models import PipelineConfig
from src.pipelines.raw import ingest_raw
from src.writers.catalog_writer import write_catalog

logger = logging.getLogger(__name__)


def run_pipeline(
    spark: SparkSession,
    config: PipelineConfig,
    *,
    silver_transform: Callable[[DataFrame], DataFrame] | None = None,
    gold_transform: Callable[[DataFrame], DataFrame] | None = None,
    checkpoints: CheckpointStore | None = None,
    upper: datetime | None = None,
    run_id: str | None = None,
) -> str:
    """Run a batch; full-refresh silver/gold publish only after bronze succeeds.

    Callers must serialize runs for each pipeline. Publication transforms are
    injected by the company SSOT team and product owners, respectively.
    """
    if config.silver_table and silver_transform is None:
        raise ValueError("Publishing silver requires a company-owned transform.")
    if config.gold_table and gold_transform is None:
        raise ValueError("Publishing gold requires a product-owned transform.")
    spark.conf.set("spark.sql.session.timeZone", "UTC")
    upper = upper or datetime.now(timezone.utc)
    run_id = run_id or str(uuid4())
    checkpoints = checkpoints if checkpoints is not None else DeltaCheckpointStore(spark, config.checkpoint_table)
    ingest_raw(spark, config, checkpoints, upper=upper, run_id=run_id)
    consolidate_bronze(spark, config, checkpoints, upper=upper, run_id=run_id)
    if config.silver_table and silver_transform is not None:
        write_catalog(silver_transform(spark.table(config.bronze_table)), config.silver_table, mode="overwrite")
    if config.gold_table and gold_transform is not None:
        source = config.bronze_table if config.gold_source == "bronze" else config.silver_table
        assert source is not None  # Validated by PipelineConfig.
        write_catalog(gold_transform(spark.table(source)), config.gold_table, mode="overwrite")
    logger.info("Pipeline complete: pipeline=%s run=%s", config.pipeline_id, run_id)
    return run_id
