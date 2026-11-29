"""Tests for src.readers.csv_reader."""

import tempfile
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql.types import IntegerType, StringType, StructField, StructType

from src.readers.csv_reader import read_csv

_SCHEMA = StructType(
    [
        StructField("id", IntegerType(), nullable=False),
        StructField("name", StringType(), nullable=False),
        StructField("age", IntegerType(), nullable=True),
        StructField("salary", IntegerType(), nullable=True),
    ]
)

_CSV_CONTENT = "id,name,age,salary\n1,Alice,30,50000\n2,Bob,25,45000\n3,Charlie,35,60000\n"


def test_read_csv_row_count(spark: SparkSession) -> None:
    """read_csv returns all rows from a valid CSV file."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = Path(tmpdir) / "sample_data.csv"
        csv_path.write_text(_CSV_CONTENT)
        df = read_csv(spark, csv_path, _SCHEMA)
        assert df.count() == 3


def test_read_csv_columns(spark: SparkSession) -> None:
    """read_csv preserves the schema column order."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = Path(tmpdir) / "sample_data.csv"
        csv_path.write_text(_CSV_CONTENT)
        df = read_csv(spark, csv_path, _SCHEMA)
        assert df.columns == ["id", "name", "age", "salary"]


def test_read_csv_values(spark: SparkSession) -> None:
    """read_csv reads cell values correctly."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = Path(tmpdir) / "sample_data.csv"
        csv_path.write_text(_CSV_CONTENT)
        df = read_csv(spark, csv_path, _SCHEMA)
        assert df.filter("id = 1").select("name").collect()[0][0] == "Alice"
        assert df.filter("id = 2").select("salary").collect()[0][0] == 45000
        assert df.filter("id = 3").select("age").collect()[0][0] == 35


def test_read_csv_option_override(spark: SparkSession) -> None:
    """read_csv accepts option overrides (e.g. custom delimiter)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = Path(tmpdir) / "sample_data.csv"
        csv_path.write_text("id|name|age|salary\n1|Alice|30|50000\n")
        df = read_csv(spark, csv_path, _SCHEMA, options={"sep": "|"})
        assert df.count() == 1
        assert df.collect()[0]["name"] == "Alice"
