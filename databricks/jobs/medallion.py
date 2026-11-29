"""Manual example job; one run owns every stage of a single pipeline.

Python because compute is chosen from a variable: an empty ``existing_cluster_id`` (default)
runs on a job cluster (on-demand driver pool, spot worker pool) under the job cluster policy;
a cluster ID reuses that all-purpose cluster instead.
"""

from pathlib import Path

from databricks.bundles.core import Bundle
from databricks.bundles.jobs import (
    AutoScale,
    ClusterSpec,
    DataSecurityMode,
    Job,
    JobCluster,
    Library,
    NotebookTask,
    QueueSettings,
    Task,
)

JOB_KEY = "medallion_example"
JOB_CLUSTER_KEY = "medallion"
DRIVER_POOL_ID = "${resources.instance_pools.medallion_driver_pool.id}"
WORKER_POOL_ID = "${resources.instance_pools.medallion_worker_pool.id}"
POLICY_ID = "${resources.cluster_policies.medallion_job_cluster.id}"
WHEEL = str(Path(__file__).resolve().parents[2] / "dist" / "*.whl")

JOB_CLUSTER = JobCluster(
    job_cluster_key=JOB_CLUSTER_KEY,
    new_cluster=ClusterSpec(
        spark_version="${var.spark_version}",
        policy_id=POLICY_ID,
        # Fills fixed policy values (Spark config, tags) that the spec does not repeat.
        apply_policy_default_values=True,
        # Availability comes from the pools: the driver must survive, workers may be evicted.
        instance_pool_id=WORKER_POOL_ID,
        driver_instance_pool_id=DRIVER_POOL_ID,
        data_security_mode=DataSecurityMode.SINGLE_USER,
        autoscale=AutoScale(min_workers=1, max_workers=2),
    ),
)


def build_job(existing_cluster_id: str = "") -> Job:
    """Build the example job on the given all-purpose cluster, or on the pool-backed job cluster."""
    return Job(
        name=JOB_KEY,
        tasks=[
            Task(
                task_key="customer_pipeline",
                notebook_task=NotebookTask(
                    notebook_path="${workspace.file_path}/databricks/notebooks/example_pipeline",
                    base_parameters={"config_path": "${workspace.file_path}/examples/customer_pipeline.json"},
                ),
                libraries=[Library(whl=WHEEL)],
                existing_cluster_id=existing_cluster_id or None,
                job_cluster_key=None if existing_cluster_id else JOB_CLUSTER_KEY,
            )
        ],
        job_clusters=[] if existing_cluster_id else [JOB_CLUSTER],
        max_concurrent_runs=1,
        queue=QueueSettings(enabled=True),
    )


def load(bundle: Bundle) -> Job:
    """Build the job for the selected target."""
    value = bundle.variables.get("existing_cluster_id")
    return build_job("" if value is None else str(value).strip())
