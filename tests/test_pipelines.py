"""Pipeline contracts: cursor windows, write ordering, recovery, and ownership."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from pydantic import ValidationError
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from src.pipelines.bronze import consolidate_bronze
from src.pipelines.checkpoints import DeltaCheckpointStore
from src.pipelines.models import PipelineConfig, SourceConfig, load_pipeline_config
from src.pipelines.raw import ingest_raw, validate_batch_time
from src.pipelines.runner import run_pipeline

_UPPER = datetime(2026, 1, 3, tzinfo=timezone.utc)
_PREVIOUS = _UPPER - timedelta(days=1)


def _mock_column() -> MagicMock:
    column = MagicMock()
    column.__le__.return_value = MagicMock()
    column.__gt__.return_value = MagicMock()
    return column


@pytest.fixture
def config() -> PipelineConfig:
    return load_pipeline_config(Path("examples/customer_pipeline.json"))


@pytest.mark.parametrize(
    "changes",
    [
        {"raw_table": "raw.crm.customers;drop"},
        {"bronze_table": "raw.crm.customers"},
        {"keys": []},
        {"keys": ["unknown"]},
        {"keys": ["customer_id", "customer_id"]},
        {"sequence_by": []},
        {"gold_source": "silver", "silver_table": None},
    ],
)
def test_invalid_pipeline_configuration(config: PipelineConfig, changes: dict) -> None:
    with pytest.raises(ValidationError):
        PipelineConfig.model_validate(config.model_dump() | changes)


@pytest.mark.parametrize(
    "changes",
    [
        {"schema_definition": {}},
        {"schema_definition": {"type": "struct", "fields": []}},
        {"path": None},
        {"format": "jdbc", "path": None, "options": {}},
        {"watermark_column": "Name"},
        {"watermark_column": "missing"},
        {"table": "raw.crm.customers"},
    ],
)
def test_invalid_source_configuration(config: PipelineConfig, changes: dict) -> None:
    with pytest.raises(ValidationError):
        SourceConfig.model_validate(config.source.model_dump() | changes)


def test_custom_source_can_use_options_only(config: PipelineConfig) -> None:
    source = SourceConfig.model_validate(config.source.model_dump() | {"format": "company_api", "path": None})
    assert source.path is None


def test_source_cannot_overwrite_itself(config: PipelineConfig) -> None:
    source = config.source.model_dump() | {"format": "delta", "path": None, "table": config.raw_table}
    with pytest.raises(ValidationError, match="source cannot"):
        PipelineConfig.model_validate(config.model_dump() | {"source": source})


@pytest.mark.parametrize("upper", [_PREVIOUS, _PREVIOUS - timedelta(days=1), _UPPER.replace(tzinfo=None)])
def test_batch_time_rejects_regression_and_naive_time(upper: datetime) -> None:
    with pytest.raises(ValueError):
        validate_batch_time(upper, _PREVIOUS)


def test_raw_preserves_payload_and_observes_timestamp_window(spark: SparkSession, config: PipelineConfig) -> None:
    frame = spark.createDataFrame(
        [
            (1, " Alice ", "gb", "active", _PREVIOUS),
            (2, " Bob ", "us", "active", _UPPER),
            (3, " Cat ", "fr", "active", _UPPER + timedelta(days=1)),
        ],
        config.source.spark_schema(),
    )
    store = MagicMock()
    store.get.return_value = _PREVIOUS
    with patch("src.pipelines.raw.read_batch", return_value=frame), patch("src.pipelines.raw.write_catalog") as write:
        ingest_raw(spark, config, store, upper=_UPPER, run_id="run_1")
    raw = write.call_args.args[0]
    assert raw.columns == [*frame.columns, "_ingested_at", "_run_id"]
    row = raw.first()
    assert row["Customer ID"] == 2 and row["Name"] == " Bob " and row["Country"] == "us"
    assert raw.select(F.unix_micros("_ingested_at")).first()[0] == int(_UPPER.timestamp() * 1_000_000)
    assert row["_run_id"] == "run_1"
    store.advance.assert_called_once_with(config.pipeline_id, "raw", _UPPER, "run_1")


def test_raw_write_failure_does_not_advance_checkpoint(config: PipelineConfig) -> None:
    store = MagicMock()
    store.get.return_value = None
    snapshot = config.model_copy(update={"source": config.source.model_copy(update={"watermark_column": None})})
    with (
        patch("src.pipelines.raw.read_batch"),
        patch("src.pipelines.raw.F.lit"),
        patch("src.pipelines.raw.write_catalog", side_effect=RuntimeError("write failed")),
        pytest.raises(RuntimeError, match="write failed"),
    ):
        ingest_raw(MagicMock(), snapshot, store, upper=_UPPER, run_id="failed")
    store.advance.assert_not_called()


def test_bronze_write_failure_does_not_advance_checkpoint(config: PipelineConfig) -> None:
    store = MagicMock()
    store.get.side_effect = [_PREVIOUS, _UPPER]
    with (
        patch("src.pipelines.bronze.F.col", return_value=_mock_column()),
        patch("src.pipelines.bronze.F.lit"),
        patch("src.pipelines.bronze.prepare_bronze"),
        patch("src.pipelines.bronze.merge_catalog", side_effect=RuntimeError("merge failed")),
        pytest.raises(RuntimeError, match="merge failed"),
    ):
        consolidate_bronze(MagicMock(), config, store, upper=_UPPER, run_id="failed")
    store.advance.assert_not_called()


@pytest.mark.parametrize(
    "bootstrap,mode,expected_filters", [(False, "merge", 2), (True, "merge", 1), (False, "overwrite", 1)]
)
def test_bronze_overwrite_and_bootstrap_read_full_history(
    config: PipelineConfig, bootstrap: bool, mode: str, expected_filters: int
) -> None:
    config = config.model_copy(update={"bronze_mode": mode})
    spark = MagicMock()
    spark.catalog.tableExists.return_value = not bootstrap
    frame = MagicMock()
    frame.filter.return_value = frame
    spark.table.return_value = frame
    store = MagicMock()
    store.get.side_effect = [_PREVIOUS, _UPPER]
    with (
        patch("src.pipelines.bronze.F.col", return_value=_mock_column()),
        patch("src.pipelines.bronze.F.lit"),
        patch("src.pipelines.bronze.prepare_bronze"),
        patch("src.pipelines.bronze.merge_catalog"),
        patch("src.pipelines.bronze.write_catalog"),
    ):
        consolidate_bronze(spark, config, store, upper=_UPPER, run_id="run")
    assert frame.filter.call_count == expected_filters
    store.advance.assert_called_once()


def test_bronze_cannot_overtake_raw(config: PipelineConfig) -> None:
    store = MagicMock()
    store.get.side_effect = [None, _PREVIOUS]
    with pytest.raises(ValueError, match="beyond"):
        consolidate_bronze(MagicMock(), config, store, upper=_UPPER, run_id="invalid")
    store.advance.assert_not_called()


@pytest.mark.parametrize("gold_source", ["bronze", "silver"])
def test_runner_routes_gold_and_publishes_after_bronze(config: PipelineConfig, gold_source: str) -> None:
    config = config.model_copy(update={"gold_source": gold_source})
    spark = MagicMock()
    silver, gold = MagicMock(), MagicMock()
    with (
        patch("src.pipelines.runner.ingest_raw") as raw,
        patch("src.pipelines.runner.consolidate_bronze") as bronze,
        patch("src.pipelines.runner.write_catalog") as publish,
    ):
        result = run_pipeline(spark, config, silver_transform=silver, gold_transform=gold, upper=_UPPER, run_id="run")
    assert result == "run"
    raw.assert_called_once()
    bronze.assert_called_once()
    expected = config.bronze_table if gold_source == "bronze" else config.silver_table
    assert spark.table.call_args.args == (expected,)
    assert publish.call_count == 2


def test_missing_transform_fails_before_ingestion(config: PipelineConfig) -> None:
    with patch("src.pipelines.runner.ingest_raw") as raw, pytest.raises(ValueError, match="company-owned"):
        run_pipeline(MagicMock(), config)
    raw.assert_not_called()


def test_delta_checkpoint_missing_table() -> None:
    spark = MagicMock()
    spark.catalog.tableExists.return_value = False
    assert DeltaCheckpointStore(spark, "raw.pipeline_control.checkpoints").get("customers", "raw") is None


def test_delta_checkpoint_reads_utc(spark: SparkSession) -> None:
    frame = spark.createDataFrame(
        [("customers", "raw", _UPPER)], "pipeline_id string, stage string, watermark timestamp"
    )
    session = MagicMock()
    session.table.return_value = frame
    assert DeltaCheckpointStore(session, "raw.pipeline_control.checkpoints").get("customers", "raw") == _UPPER


def test_checkpoint_does_not_relabel_driver_local_timestamp() -> None:
    frame = MagicMock()
    frame.filter.return_value = frame
    frame.select.return_value = frame
    frame.first.return_value = {
        "watermark": (_UPPER + timedelta(hours=3)).replace(tzinfo=None),
        "watermark_micros": int(_UPPER.timestamp() * 1_000_000),
    }
    session = MagicMock()
    session.table.return_value = frame
    with patch("src.pipelines.checkpoints.F.col"), patch("src.pipelines.checkpoints.F.unix_micros"):
        result = DeltaCheckpointStore(session, "raw.pipeline_control.checkpoints").get("customers", "raw")
    assert result == _UPPER


def test_delta_checkpoint_advance_is_monotonic(spark: SparkSession) -> None:
    with patch("src.pipelines.checkpoints.merge_catalog") as merge:
        DeltaCheckpointStore(spark, "raw.pipeline_control.checkpoints").advance("customers", "bronze", _UPPER, "run")
    assert merge.call_args.kwargs == {"keys": ["pipeline_id", "stage"], "sequence_by": ["watermark"]}
