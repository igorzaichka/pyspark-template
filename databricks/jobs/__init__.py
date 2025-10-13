# Databricks notebook source
"""Databricks Asset Bundle job definitions and resource loader."""

import importlib

from databricks.bundles.core import (
    Bundle,
    Resources,
    load_resources_from_current_package_module,
    load_resources_from_package_module,
)


def load_resources(bundle: Bundle) -> Resources:
    """Load bundle resources; called by Databricks CLI during deployment.

    Referenced in ``databricks.yml``. Loads dev-local jobs when the target is
    ``dev_local``; otherwise loads all resources from this package.
    Not used after deployment.
    """
    if bundle.target == "dev_local":
        local_module = importlib.import_module("dev_local_jobs")
        return load_resources_from_package_module(local_module)
    else:
        return load_resources_from_current_package_module()
