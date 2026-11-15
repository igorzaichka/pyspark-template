"""Customer example wiring company SSOT and product-owned mart transformations."""

from pyspark.sql import SparkSession

from src.pipelines.models import PipelineConfig
from src.pipelines.runner import run_pipeline
from src.transformations.marts import customer_counts, customer_ssot


def run_customer_pipeline(spark: SparkSession, config: PipelineConfig) -> str:
    """Run the customer example; replace these transforms for another domain."""
    return run_pipeline(spark, config, silver_transform=customer_ssot, gold_transform=customer_counts)
