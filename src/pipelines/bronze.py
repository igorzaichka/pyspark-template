"""Consolidate append-only raw history into the latest business-key records."""

import logging
from datetime import datetime

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from src.pipelines.checkpoints import CheckpointStore
from src.pipelines.models import PipelineConfig
from src.pipelines.raw import validate_batch_time
from src.transformations.bronze import prepare_bronze
from src.writers.catalog_writer import merge_catalog, write_catalog

logger = logging.getLogger(__name__)


def consolidate_bronze(
    spark: SparkSession, config: PipelineConfig, checkpoints: CheckpointStore, *, upper: datetime, run_id: str
) -> None:
    """Merge new raw batches, or rebuild from full history for overwrite/bootstrap."""
    previous = checkpoints.get(config.pipeline_id, "bronze")
    validate_batch_time(upper, previous)
    raw_bound = checkpoints.get(config.pipeline_id, "raw")
    if raw_bound is None or upper > raw_bound:
        raise ValueError("Bronze cannot advance beyond the successful raw checkpoint.")
    frame = spark.table(config.raw_table).filter(F.col("_ingested_at") <= F.lit(upper))
    bootstrap = not spark.catalog.tableExists(config.bronze_table)
    if config.bronze_mode == "merge" and not bootstrap and previous is not None:
        frame = frame.filter(F.col("_ingested_at") > F.lit(previous))
    sequence = [*config.sequence_by, "_ingested_at"]
    bronze = prepare_bronze(frame, keys=config.keys, sequence_by=sequence)
    if config.bronze_mode == "overwrite":
        write_catalog(bronze, config.bronze_table, mode="overwrite")
    else:
        merge_catalog(spark, bronze, config.bronze_table, keys=config.keys, sequence_by=[*sequence, "_record_hash"])
    checkpoints.advance(config.pipeline_id, "bronze", upper, run_id)
    logger.info("Bronze batch committed: pipeline=%s run=%s mode=%s", config.pipeline_id, run_id, config.bronze_mode)
