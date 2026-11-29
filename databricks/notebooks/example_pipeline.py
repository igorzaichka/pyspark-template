# Databricks notebook source
"""Thin launcher: business logic and layer ownership remain in src/."""

from src.pipelines.customers import run_customer_pipeline
from src.pipelines.models import load_pipeline_config
from src.spark.session import create_spark_session

dbutils.widgets.text("config_path", "")  # noqa: F821
config_path = dbutils.widgets.get("config_path")  # noqa: F821
if not config_path:
    raise ValueError("Set config_path to the workspace path of a pipeline JSON specification.")

spark = create_spark_session()
run_customer_pipeline(spark, load_pipeline_config(config_path))
