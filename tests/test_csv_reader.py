"""Tests for CSV reading functionality with PySpark."""

import tempfile
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql.types import IntegerType, StringType, StructField, StructType


def test_read_csv_with_options(spark: SparkSession) -> None:
    """Test reading CSV file with local Spark and specified options."""
    csv_options = {
        "header": "true",
        "sep": ",",
        "encoding": "utf-8",
        "quote": '"',
        "escape": '"',
        "lineSep": "\n",
        "multiline": "true",
        "pathGlobFilter": "*.[Cc][Ss][Vv]*",
        "recursiveFileLookup": "true",
        "mode": "FAILFAST",
        "inferSchema": "false",
        "enforceSchema": "false",
    }

    schema = StructType(
        [
            StructField("id", IntegerType(), nullable=False),
            StructField("name", StringType(), nullable=False),
            StructField("age", IntegerType(), nullable=True),
            StructField("salary", IntegerType(), nullable=True),
        ]
    )

    # Create temporary CSV file
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = Path(tmpdir) / "sample_data.csv"
        csv_path.write_text("id,name,age,salary\n" "1,Alice,30,50000\n" "2,Bob,25,45000\n" "3,Charlie,35,60000\n")

        # Read CSV with Spark
        df = spark.read.schema(schema).options(**csv_options).csv(str(csv_path))

        # Assertions
        assert df.count() == 3
        assert df.columns == ["id", "name", "age", "salary"]
        assert df.filter("id = 1").select("name").collect()[0][0] == "Alice"
        assert df.filter("id = 2").select("salary").collect()[0][0] == 45000
        assert df.filter("id = 3").select("age").collect()[0][0] == 35
