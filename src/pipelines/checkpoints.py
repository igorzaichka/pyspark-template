"""Delta technical checkpoints, committed only after successful stage writes."""

from datetime import datetime, timedelta, timezone
from typing import Protocol

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import StringType, StructField, StructType, TimestampType

from src.writers.catalog_writer import merge_catalog, qualified_table_name


class CheckpointStore(Protocol):
    """Expose stage progress independently from storage for deterministic tests."""

    def get(self, pipeline_id: str, stage: str) -> datetime | None:
        """Return the last successfully committed UTC upper bound."""
        ...

    def advance(self, pipeline_id: str, stage: str, watermark: datetime, run_id: str) -> None:
        """Commit progress after the corresponding data write succeeds."""
        ...


class DeltaCheckpointStore:
    """Store one progress record per pipeline/stage in a managed Delta table."""

    def __init__(self, spark: SparkSession, table: str) -> None:
        """Bind the store to an existing catalog/schema; tables bootstrap on write."""
        qualified_table_name(table)
        self.spark = spark
        self.table = table

    def get(self, pipeline_id: str, stage: str) -> datetime | None:
        """Read UTC epoch microseconds, independent of the driver's local timezone."""
        if not self.spark.catalog.tableExists(self.table):
            return None
        row = (
            self.spark.table(self.table)
            .filter((F.col("pipeline_id") == pipeline_id) & (F.col("stage") == stage))
            .select(F.unix_micros("watermark").alias("watermark_micros"))
            .first()
        )
        if row is None:
            return None
        return datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=row["watermark_micros"])

    def advance(self, pipeline_id: str, stage: str, watermark: datetime, run_id: str) -> None:
        """Merge monotonic stage progress; this is separate from the data transaction."""
        schema = StructType(
            [
                StructField("pipeline_id", StringType(), False),
                StructField("stage", StringType(), False),
                StructField("watermark", TimestampType(), False),
                StructField("run_id", StringType(), False),
            ]
        )
        frame = self.spark.createDataFrame([(pipeline_id, stage, watermark, run_id)], schema)
        merge_catalog(self.spark, frame, self.table, keys=["pipeline_id", "stage"], sequence_by=["watermark"])
