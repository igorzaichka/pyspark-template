"""Tests for main module."""

import logging
from unittest.mock import patch

import pytest

from src.main import main


def test_main_logs_startup_message(caplog: pytest.LogCaptureFixture) -> None:
    """main() logs the application name and environment at INFO level.

    Parameters
    ----------
    caplog : pytest.LogCaptureFixture
        Pytest fixture to capture log output.
    """
    with patch("src.main.create_spark_session"), caplog.at_level(logging.INFO):
        main()
    assert any("pyspark-template" in record.message for record in caplog.records)


def test_main_runs_configured_pipeline_and_releases_spark() -> None:
    with (
        patch("src.main.create_spark_session") as create,
        patch("src.main.load_pipeline_config") as load,
        patch("src.main.run_customer_pipeline") as run,
    ):
        main("customers.json")
    load.assert_called_once_with("customers.json")
    run.assert_called_once_with(create.return_value, load.return_value)
    create.return_value.stop.assert_called_once()


def test_main_releases_spark_after_pipeline_failure() -> None:
    with (
        patch("src.main.create_spark_session") as create,
        patch("src.main.load_pipeline_config"),
        patch("src.main.run_customer_pipeline", side_effect=RuntimeError("pipeline failed")),
        pytest.raises(RuntimeError, match="pipeline failed"),
    ):
        main("customers.json")
    create.return_value.stop.assert_called_once()
