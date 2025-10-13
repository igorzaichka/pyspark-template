"""Tests for PySpark fixture configuration."""

from pyspark.sql import SparkSession


def test_spark_fixture(spark: SparkSession) -> None:
    """Test that Spark fixture works."""
    assert spark is not None
    df = spark.createDataFrame([(1, "a"), (2, "b")], ["id", "value"])
    assert df.count() == 2
