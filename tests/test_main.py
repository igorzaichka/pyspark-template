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
