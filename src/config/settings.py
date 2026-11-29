"""Application configuration using Pydantic Settings.

Reads from environment variables and an optional ``.env`` file.
On Databricks, environment variables are injected by the cluster config
defined in ``databricks.yml``; secrets come from Azure Key Vault.

Example
-------
>>> from src.config.settings import Settings
>>> settings = Settings()
>>> settings.environment
'dev'
"""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Project-wide settings resolved from env vars / .env file.

    Attributes
    ----------
    app_name : str
        Human-readable application name used in logs and Spark UI.
    environment : str
        Deployment environment: ``dev``, ``test``, or ``prod``.
    log_level : str
        Python logging level (``DEBUG``, ``INFO``, ``WARNING``, ``ERROR``).
    spark_app_name : str
        Name passed to SparkSession for the Spark UI.
    spark_shuffle_partitions : int
        ``spark.sql.shuffle.partitions``; leave at 200 for production.
        AQE will coalesce small post-shuffle partitions automatically.
    input_path : str
        Root path for input datasets (Databricks Volume path or ADLS URI).
    output_path : str
        Root path for output datasets (Databricks Volume path or ADLS URI).
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = Field(default="pyspark-template", description="Application name")
    environment: str = Field(default="dev", description="Deployment environment (dev/test/prod)")
    log_level: str = Field(default="INFO", description="Python logging level")

    # Spark
    spark_app_name: str = Field(default="pyspark-template", description="Spark application name / UI label")
    spark_shuffle_partitions: int = Field(default=200, description="spark.sql.shuffle.partitions")

    # Data paths (Databricks Volumes or ADLS Gen2 URIs — no DBFS)
    input_path: str = Field(default="", description="Root path for input datasets")
    output_path: str = Field(default="", description="Root path for output datasets")
