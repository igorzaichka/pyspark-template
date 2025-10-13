"""Main entry point for PySpark Template Application."""

import logging

from src.config.settings import Settings
from src.spark.session import create_spark_session

logger = logging.getLogger(__name__)


def main() -> None:
    """Initialise settings, configure logging, and run the application."""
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

    # TODO: replace with your ETL pipeline call, for example:
    # pipeline = MyPipeline(spark, settings)
    # pipeline.run()

    spark.stop()


if __name__ == "__main__":
    main()
