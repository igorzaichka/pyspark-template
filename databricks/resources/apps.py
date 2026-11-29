"""Pipeline operations Databricks App.

Python because the app name must be derived per deployment: apps get no preset prefix and
names allow only lowercase letters, digits and hyphens, at most 30 characters. The app uses
the Jobs API only, so no SQL warehouse is involved; pipeline code runs on job compute.
"""

import re

from databricks.bundles.apps import (
    App,
    AppConfig,
    AppEnvVar,
    AppResource,
    AppResourceJob,
    AppResourceJobJobPermission,
)
from databricks.bundles.core import Bundle, Resources

from resources._common import RELEASE_TARGET, text

APP_KEY = "medallion_monitor"
BASE_NAME = "medallion-monitor"
MAX_NAME_LENGTH = 30
JOB_RESOURCE = "medallion-job"


def app_name(bundle: Bundle) -> str:
    """Return a valid, deployment-unique app name, e.g. ``feat-x-medallion-monitor``."""
    if bundle.target == RELEASE_TARGET:
        return BASE_NAME
    label = re.sub(r"[^a-z0-9]+", "-", (text(bundle, "deployment_name") or bundle.target).lower()).strip("-")
    label = label[: MAX_NAME_LENGTH - len(BASE_NAME) - 1].strip("-")
    return f"{label}-{BASE_NAME}" if label else BASE_NAME


def build(bundle: Bundle) -> App:
    """Build the app with permission to view and trigger runs of the example job."""
    return App(
        name=app_name(bundle),
        description="Recent runs of the medallion example job, with a run-now action.",
        source_code_path="${workspace.file_path}/databricks/apps/medallion_monitor",
        config=AppConfig(
            command=["streamlit", "run", "app.py"],
            env=[AppEnvVar(name="MEDALLION_JOB_ID", value_from=JOB_RESOURCE)],
        ),
        resources=[
            AppResource(
                name=JOB_RESOURCE,
                job=AppResourceJob(
                    id="${resources.jobs.medallion_example.id}", permission=AppResourceJobJobPermission.CAN_MANAGE_RUN
                ),
            )
        ],
        # Omitted `lifecycle.started` creates the app without compute; start it with `bundle run`.
    )


def load(bundle: Bundle) -> Resources:
    """Return the monitor app for shared targets."""
    resources = Resources()
    resources.add_app(APP_KEY, build(bundle))
    return resources
