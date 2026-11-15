"""Customer example tests make silver and gold ownership observable."""

from datetime import datetime

from pyspark.sql import SparkSession
from pyspark.sql.types import StringType, StructField, StructType, TimestampType

from src.transformations.marts import customer_counts, customer_ssot

_SCHEMA = StructType(
    [
        StructField("customer_id", StringType()),
        StructField("name", StringType()),
        StructField("country", StringType()),
        StructField("status", StringType()),
        StructField("updated_at", TimestampType()),
    ]
)


def test_customer_ssot_applies_shared_conventions_and_preserves_statuses(spark: SparkSession) -> None:
    timestamp = datetime(2025, 1, 1)
    df = spark.createDataFrame(
        [("1", " Alice ", "us", "active", timestamp), ("2", " Bob ", "gb", "inactive", timestamp)], _SCHEMA
    )
    result = customer_ssot(df)
    assert result.columns == ["customer_id", "name", "country", "status", "updated_at"]
    assert result.count() == 2
    assert result.filter("name = 'Alice' AND country = 'US' AND status = 'active'").count() == 1
    assert result.filter("name = 'Bob' AND country = 'GB' AND status = 'inactive'").count() == 1
    assert result.filter(result.updated_at == timestamp).count() == 2


def test_customer_ssot_preserves_null_business_attributes(spark: SparkSession) -> None:
    df = spark.createDataFrame([("1", None, None, None, None)], _SCHEMA)
    result = customer_ssot(df)
    assert result.filter("name IS NULL AND country IS NULL AND status IS NULL AND updated_at IS NULL").count() == 1


def test_customer_counts_filters_active_as_a_product_rule(spark: SparkSession) -> None:
    df = spark.createDataFrame(
        [
            ("1", "Alice", "us", "active", None),
            ("2", "Bob", "us", "active", None),
            ("3", "Carol", "gb", "inactive", None),
            ("4", "David", "gb", "active", None),
            ("5", "Eve", "gb", None, None),
        ],
        _SCHEMA,
    )
    result = customer_counts(df)
    assert result.columns == ["country", "customer_count"]
    assert result.count() == 2
    assert result.filter("country = 'us' AND customer_count = 2").count() == 1
    assert result.filter("country = 'gb' AND customer_count = 1").count() == 1
    assert customer_counts(customer_ssot(df)).filter("country = 'US' AND customer_count = 2").count() == 1


def test_customer_counts_supports_empty_input(spark: SparkSession) -> None:
    assert customer_counts(spark.createDataFrame([], _SCHEMA)).count() == 0
