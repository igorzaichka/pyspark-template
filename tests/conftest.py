"""Pytest configuration for PySpark tests."""

import os

import pytest
from pyspark import SparkConf, SparkContext, sql

# Remove Databricks env vars before anything else
os.environ.pop("SPARK_REMOTE", None)
os.environ.pop("DATABRICKS_HOST", None)
os.environ.pop("DATABRICKS_TOKEN", None)
os.environ.pop("SPARK_CONNECT_MODE_ENABLED", None)


@pytest.fixture(scope="session")
def spark() -> sql.SparkSession:  # type: ignore[return-value]
    """Create a local Spark session for testing."""
    sparkConf = SparkConf().setMaster("local[*]")
    sc = SparkContext.getOrCreate(sparkConf)
    spark_session = sql.SparkSession(sc)

    yield spark_session

    spark_session.stop()
