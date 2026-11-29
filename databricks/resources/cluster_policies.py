"""Job cluster policy; Python because the definition is generated from ``var.spark_conf``."""

from typing import Any

from databricks.bundles.cluster_policies import ClusterPolicy, ClusterPolicyPermission, ClusterPolicyPermissionLevel
from databricks.bundles.core import Bundle, Resources

from resources._common import ENGINEERING_GROUP, RUN_AS

POLICY_KEY = "medallion_job_cluster"
DRIVER_POOL_ID = "${resources.instance_pools.medallion_driver_pool.id}"
WORKER_POOL_ID = "${resources.instance_pools.medallion_worker_pool.id}"


def _fixed(value: Any, *, hidden: bool = False) -> dict[str, Any]:
    rule: dict[str, Any] = {"type": "fixed", "value": value}
    if hidden:
        rule["hidden"] = True
    return rule


def policy_definition(bundle: Bundle) -> dict[str, Any]:
    """Build the policy: pinned runtime, on-demand driver / spot worker pools, dedicated UC access, Spark config."""
    spark_conf: dict[str, Any] = bundle.variables.get("spark_conf") or {}
    max_workers = int(bundle.variables.get("job_cluster_max_workers") or 4)
    definition: dict[str, Any] = {
        "cluster_type": _fixed("job"),
        "spark_version": _fixed("${var.spark_version}"),
        "instance_pool_id": _fixed(WORKER_POOL_ID, hidden=True),
        "driver_instance_pool_id": _fixed(DRIVER_POOL_ID, hidden=True),
        "data_security_mode": _fixed("SINGLE_USER"),
        "autoscale.min_workers": {"type": "range", "minValue": 1, "defaultValue": 1},
        "autoscale.max_workers": {"type": "range", "maxValue": max_workers, "defaultValue": min(2, max_workers)},
        "custom_tags.environment": _fixed("${var.environment}"),
    }
    definition.update({f"spark_conf.{key}": _fixed(str(value)) for key, value in sorted(spark_conf.items())})
    return definition


def load(bundle: Bundle) -> Resources:
    """Return the job cluster policy (cluster policies are not covered by bundle-level permissions)."""
    resources = Resources()
    resources.add_cluster_policy(
        POLICY_KEY,
        ClusterPolicy(
            name="policy_medallion_job_cluster",
            description="Medallion job clusters: pinned DBR, on-demand driver, spot workers, template Spark config.",
            definition=policy_definition(bundle),
            permissions=[
                ClusterPolicyPermission(service_principal_name=RUN_AS, level=ClusterPolicyPermissionLevel.CAN_USE),
                ClusterPolicyPermission(group_name=ENGINEERING_GROUP, level=ClusterPolicyPermissionLevel.CAN_USE),
            ],
        ),
    )
    return resources
