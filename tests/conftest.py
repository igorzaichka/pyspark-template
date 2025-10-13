"""Pytest configuration for PySpark tests."""

import os
from collections.abc import Generator

import pytest
from pyspark.sql import SparkSession

from src.spark.session import create_spark_session

# Remove Databricks env vars before anything else to force local mode.
os.environ.pop("SPARK_REMOTE", None)
os.environ.pop("DATABRICKS_HOST", None)
os.environ.pop("DATABRICKS_TOKEN", None)
os.environ.pop("SPARK_CONNECT_MODE_ENABLED", None)
os.environ.pop("DATABRICKS_RUNTIME_VERSION", None)


@pytest.fixture(scope="session")
def spark() -> Generator[SparkSession, None, None]:
    """Create a local Spark session for testing.

    Yields
    ------
    SparkSession
        Configured local Spark session shared across the test session.
    """
    session = create_spark_session(
        app_name="pyspark-template-tests",
        # Keep shuffle partitions low for fast local tests.
        config_overrides={"spark.sql.shuffle.partitions": "2"},
    )
    session.sparkContext.setLogLevel("WARN")

    yield session

    session.stop()
