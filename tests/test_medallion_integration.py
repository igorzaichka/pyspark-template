"""Exercise batch history, checkpoint-failure replay, and publication on real Delta."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from src.pipelines.bronze import consolidate_bronze
from src.pipelines.checkpoints import DeltaCheckpointStore
from src.pipelines.models import PipelineConfig, load_pipeline_config
from src.pipelines.runner import run_pipeline
from src.transformations.marts import customer_counts, customer_ssot
from src.writers.catalog_writer import qualified_table_name, write_catalog


class _FailFirstRawCheckpoint:
    def __init__(self, store: DeltaCheckpointStore) -> None:
        self.store = store
        self.failed = False

    def get(self, pipeline_id: str, stage: str) -> datetime | None:
        return self.store.get(pipeline_id, stage)

    def advance(self, pipeline_id: str, stage: str, watermark: datetime, run_id: str) -> None:
        if stage == "raw" and not self.failed:
            self.failed = True
            raise RuntimeError("checkpoint write interrupted")
        self.store.advance(pipeline_id, stage, watermark, run_id)


def test_medallion_replay_increment_stale_record_and_full_rebuild(spark: SparkSession, tmp_path: Path) -> None:
    source = tmp_path / "customers.csv"
    initial = (
        "Customer ID,Name,Country,Status,Updated At\n"
        "1, Alice ,gb,active,2026-01-01T00:00:00Z\n"
        "1, Alice Updated ,us,active,2026-01-02T00:00:00Z\n"
        "2,Bob,de,inactive,2026-01-02T00:00:00Z\n"
    )
    source.write_text(initial, encoding="utf-8")
    spec = load_pipeline_config("examples/customer_pipeline.json").model_dump()
    spec["source"]["path"] = str(source)
    prefix = f"spark_catalog.default.medallion_{uuid4().hex}"
    tables = {
        field: f"{prefix}_{field}"
        for field in ("raw_table", "bronze_table", "checkpoint_table", "silver_table", "gold_table")
    }
    config = PipelineConfig.model_validate(spec | tables)
    store = DeltaCheckpointStore(spark, config.checkpoint_table)
    interrupted = _FailFirstRawCheckpoint(store)
    upper = datetime(2026, 1, 3, tzinfo=timezone.utc)

    def run(at: datetime, specification: PipelineConfig = config) -> None:
        run_pipeline(
            spark,
            specification,
            silver_transform=customer_ssot,
            gold_transform=customer_counts,
            checkpoints=interrupted,
            upper=at,
        )

    try:
        with pytest.raises(RuntimeError, match="checkpoint write interrupted"):
            run(upper)
        assert spark.table(config.raw_table).count() == 3
        assert store.get(config.pipeline_id, "raw") is None

        run(upper + timedelta(days=1))
        assert spark.table(config.raw_table).count() == 6
        assert spark.table(config.bronze_table).count() == 2
        assert spark.table(config.raw_table).filter("Name = ' Alice Updated '").count() == 2
        assert spark.table(tables["silver_table"]).filter("name = 'Alice Updated' AND country = 'US'").count() == 1
        gold = spark.table(tables["gold_table"]).first()
        assert gold is not None and gold.asDict() == {"country": "US", "customer_count": 1}

        source.write_text(
            initial + "1,Alice Latest,gb,active,2026-01-05T00:00:00Z\n3,Cat,fr,active,2026-01-05T00:00:00Z\n",
            encoding="utf-8",
        )
        run(upper + timedelta(days=3))
        assert spark.table(config.raw_table).count() == 8
        assert spark.table(config.bronze_table).count() == 3

        stale_bound = upper + timedelta(days=4)
        stale = spark.createDataFrame(
            [(1, "stale", "gb", "active", upper - timedelta(days=2))], config.source.spark_schema()
        )
        stale = stale.withColumn("_ingested_at", F.lit(stale_bound)).withColumn("_run_id", F.lit("late_reconciliation"))
        write_catalog(stale, config.raw_table, append_only=True, cluster_by=["_ingested_at"])
        store.advance(config.pipeline_id, "raw", stale_bound, "late_reconciliation")
        consolidate_bronze(spark, config, store, upper=stale_bound, run_id="stale")
        latest = spark.table(config.bronze_table).filter("customer_id = 1").first()
        assert latest is not None and latest["name"] == "Alice Latest"

        run(upper + timedelta(days=5), config.model_copy(update={"bronze_mode": "overwrite"}))
        assert spark.table(config.raw_table).count() == 9
        assert spark.table(config.bronze_table).count() == 3
        assert spark.table(tables["gold_table"]).count() == 2
    finally:
        for table in tables.values():
            spark.sql(f"DROP TABLE IF EXISTS {qualified_table_name(table)}")
