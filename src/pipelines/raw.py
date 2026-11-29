"""Append source payloads unchanged, with only technical lineage columns added."""

import logging
from datetime import datetime, timezone

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from src.pipelines.checkpoints import CheckpointStore
from src.pipelines.models import PipelineConfig
from src.readers.batch_reader import read_batch
from src.writers.catalog_writer import write_catalog

logger = logging.getLogger(__name__)


def validate_batch_time(upper: datetime, previous: datetime | None) -> None:
    """Require an aware UTC bound that strictly advances the stage cursor."""
    if upper.tzinfo is None or upper.utcoffset() != timezone.utc.utcoffset(upper):
        raise ValueError("Batch time must be timezone-aware UTC.")
    if previous is not None and upper <= previous:
        raise ValueError("Batch time must be later than the last successful checkpoint.")


def ingest_raw(
    spark: SparkSession, config: PipelineConfig, checkpoints: CheckpointStore, *, upper: datetime, run_id: str
) -> None:
    """Append a (previous, upper] timestamp increment or a full source snapshot.

    Raw append and checkpoint are separate Delta transactions. A failure between
    them replays payloads on retry; bronze consolidation absorbs those duplicates.
    """
    previous = checkpoints.get(config.pipeline_id, "raw")
    validate_batch_time(upper, previous)
    source = config.source
    frame = read_batch(
        spark,
        format=source.format,
        schema=source.spark_schema(),
        path=source.path,
        table=source.table,
        options=source.options,
    )
    if source.watermark_column:
        cursor = F.col(f"`{source.watermark_column.replace('`', '``')}`")
        if frame.filter(cursor.isNull()).limit(1).count():
            raise ValueError("Source watermark timestamps cannot be null.")
        frame = frame.filter(cursor <= F.lit(upper))
        if previous is not None:
            frame = frame.filter(cursor > F.lit(previous))
    raw = frame.withColumn("_ingested_at", F.lit(upper)).withColumn("_run_id", F.lit(run_id))
    write_catalog(raw, config.raw_table, mode="append", cluster_by=["_ingested_at"], append_only=True)
    checkpoints.advance(config.pipeline_id, "raw", upper, run_id)
    logger.info("Raw batch committed: pipeline=%s run=%s upper=%s", config.pipeline_id, run_id, upper.isoformat())
