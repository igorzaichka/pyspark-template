# Databricks notebook source
"""Databricks Asset Bundle job definitions and resource loader."""

import importlib

from databricks.bundles.core import (
    Bundle,
    Resources,
    load_resources_from_current_package_module,
    load_resources_from_package_module,
)

from jobs import medallion


def load_resources(bundle: Bundle) -> Resources:
    """Load bundle jobs; called by Databricks CLI during deployment.

    Referenced in ``databricks.yml``. Loads dev-local jobs when the target is
    ``dev_local``; otherwise loads module-level jobs from this package plus jobs
    whose definition depends on bundle variables. Not used after deployment.
    """
    if bundle.target == "dev_local":
        local_module = importlib.import_module("dev_local_jobs")
        return load_resources_from_package_module(local_module)
    resources = load_resources_from_current_package_module()
    resources.add_job(medallion.JOB_KEY, medallion.load(bundle))
    return resources
