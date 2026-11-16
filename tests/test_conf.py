"""Tests for PySpark fixture configuration."""

from typing import cast

import pandas as pd
from pyspark.sql import SparkSession
from pyspark.sql import functions as F


def test_spark_fixture(spark: SparkSession) -> None:
    """Test that Spark fixture works."""
    assert spark is not None
    df = spark.createDataFrame([(1, "a"), (2, "b")], ["id", "value"])
    assert df.count() == 2


def test_arrow_round_trip(spark: SparkSession) -> None:
    """Exercise the configured Arrow path without silently falling back."""
    previous = spark.conf.get("spark.sql.execution.arrow.pyspark.fallback.enabled")
    assert previous is not None
    spark.conf.set("spark.sql.execution.arrow.pyspark.fallback.enabled", "false")
    try:
        frame = spark.range(3).withColumn("label", F.lit("customer"))
        pandas_frame = cast(pd.DataFrame, frame.toPandas())
        restored = spark.createDataFrame(pandas_frame, schema="id BIGINT, label STRING")
        assert pandas_frame.to_dict("list") == {"id": [0, 1, 2], "label": ["customer"] * 3}
        assert restored.exceptAll(frame).isEmpty()
        assert frame.exceptAll(restored).isEmpty()
    finally:
        spark.conf.set("spark.sql.execution.arrow.pyspark.fallback.enabled", previous)
