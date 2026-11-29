"""Main entry point for PySpark Template Application."""

import logging
from argparse import ArgumentParser
from pathlib import Path

from src.config.settings import Settings
from src.pipelines.customers import run_customer_pipeline
from src.pipelines.models import load_pipeline_config
from src.spark.session import create_spark_session

logger = logging.getLogger(__name__)


def main(config_path: str | Path | None = None) -> None:
    """Initialise Spark and optionally run the configured customer example."""
    settings = Settings()

    logging.basicConfig(
        level=settings.log_level.upper(),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    logger.info("Starting %s in %s environment", settings.app_name, settings.environment)

    spark = create_spark_session(
        app_name=settings.spark_app_name,
        config_overrides={"spark.sql.shuffle.partitions": str(settings.spark_shuffle_partitions)},
    )
    logger.info("SparkSession started (Spark %s)", spark.version)

    try:
        if config_path is not None:
            run_customer_pipeline(spark, load_pipeline_config(config_path))
    finally:
        spark.stop()


if __name__ == "__main__":
    parser = ArgumentParser(description="Run the customer medallion pipeline example.")
    parser.add_argument("--config", type=Path, help="Path to a nonsecret pipeline JSON specification.")
    main(parser.parse_args().config)
