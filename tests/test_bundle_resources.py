"""Check Python-defined bundle resources and their links to the YAML resource files."""

import importlib
import json
import re
import sys
from collections.abc import Generator
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from databricks.bundles.core import Bundle

ROOT = Path(__file__).resolve().parents[1]
BUNDLE_ROOT = ROOT / "databricks"
APP_NAME = re.compile(r"[a-z0-9]([a-z0-9-]*[a-z0-9])?")
DEFAULT_VARIABLES: dict[str, Any] = {
    "deployment_name": "local",
    "environment": "dev",
    "existing_cluster_id": "",
    "job_cluster_max_workers": 4,
    "manage_unity_catalog": False,
    "key_vault_resource_id": "",
    "key_vault_dns_name": "",
    "spark_conf": {"spark.sql.session.timeZone": "UTC", "spark.sql.adaptive.enabled": "true"},
}


@pytest.fixture()
def bundle_modules(monkeypatch: pytest.MonkeyPatch) -> Generator[dict[str, ModuleType], None, None]:
    """Import the bundle's top-level ``resources`` and ``jobs`` packages as the CLI does."""
    monkeypatch.syspath_prepend(str(BUNDLE_ROOT))
    names = ("resources", "jobs", "dev_local_jobs")
    yield {name: importlib.import_module(name) for name in names[:2]}
    for module in [m for m in sys.modules if m.split(".")[0] in names]:
        sys.modules.pop(module)


def make_bundle(target: str = "development", **overrides: Any) -> Bundle:
    return Bundle(target=target, variables={**DEFAULT_VARIABLES, **overrides})


def as_dict(resource: Any) -> dict[str, Any]:
    payload: dict[str, Any] = json.loads(json.dumps(resource.as_dict()))
    return payload


def test_pipeline_objects_come_from_example_configs(bundle_modules: dict[str, ModuleType]) -> None:
    objects = importlib.import_module("resources._common").read_pipeline_objects()

    assert objects.checkpoint_tables == {"raw.pipeline_control.checkpoints"}
    assert objects.volumes == {"raw.landing.customer_files"}
    assert {"raw.crm.customers", "bronze.crm.customers", "silver.company.customers"} <= objects.tables
    assert objects.schemas == {
        "raw.landing",
        "raw.crm",
        "raw.pipeline_control",
        "bronze.crm",
        "silver.company",
        "gold.customer_product",
    }


def test_pipeline_objects_reject_partial_names(bundle_modules: dict[str, ModuleType], tmp_path: Path) -> None:
    config = tmp_path / "bad.json"
    config.write_text(json.dumps({"raw_table": "crm.customers", "bronze_table": "bronze.crm.c"}), encoding="utf-8")

    with pytest.raises(ValueError, match="three-part"):
        importlib.import_module("resources._common").read_pipeline_objects([config])


def test_dev_local_loads_no_shared_resources(bundle_modules: dict[str, ModuleType]) -> None:
    resources = bundle_modules["resources"].load_resources(make_bundle("dev_local"))

    assert not resources.apps and not resources.cluster_policies and not resources.schemas


def test_shared_target_defaults(bundle_modules: dict[str, ModuleType]) -> None:
    resources = bundle_modules["resources"].load_resources(make_bundle())

    assert set(resources.cluster_policies) == {"medallion_job_cluster"}
    assert set(resources.apps) == {"medallion_monitor"}
    assert not resources.schemas and not resources.volumes and not resources.secret_scopes
    assert not resources.diagnostics.items


def test_cluster_policy_enforces_template_spark_conf(bundle_modules: dict[str, ModuleType]) -> None:
    policies = importlib.import_module("resources.cluster_policies")
    definition = policies.policy_definition(make_bundle(job_cluster_max_workers="6"))

    assert definition["spark_conf.spark.sql.session.timeZone"] == {"type": "fixed", "value": "UTC"}
    assert definition["instance_pool_id"]["value"] == "${resources.instance_pools.medallion_worker_pool.id}"
    assert definition["driver_instance_pool_id"]["value"] == "${resources.instance_pools.medallion_driver_pool.id}"
    assert definition["autoscale.max_workers"]["maxValue"] == 6
    assert definition["cluster_type"]["value"] == "job"


@pytest.mark.parametrize(
    ("target", "label", "expected"),
    [
        ("release", "ignored", "medallion-monitor"),
        ("development", "local", "local-medallion-monitor"),
        ("development", "Feature/ABC_123-long", "feature-abc-medallion-monitor"),
        ("development", "---", "medallion-monitor"),
    ],
)
def test_app_name_is_valid_and_unique_per_deployment(
    bundle_modules: dict[str, ModuleType], target: str, label: str, expected: str
) -> None:
    apps = importlib.import_module("resources.apps")
    name = apps.app_name(make_bundle(target, deployment_name=label))

    assert name == expected
    assert APP_NAME.fullmatch(name) and len(name) <= apps.MAX_NAME_LENGTH


def test_app_binds_only_the_example_job(bundle_modules: dict[str, ModuleType]) -> None:
    app = as_dict(bundle_modules["resources"].load_resources(make_bundle()).apps["medallion_monitor"])

    assert app["resources"] == [
        {
            "name": "medallion-job",
            "job": {"id": "${resources.jobs.medallion_example.id}", "permission": "CAN_MANAGE_RUN"},
        }
    ]
    assert app["config"]["env"] == [{"name": "MEDALLION_JOB_ID", "value_from": "medallion-job"}]
    assert "lifecycle" not in app  # created without compute; started by `bundle run`
    app_source = BUNDLE_ROOT / "apps" / "medallion_monitor" / "app.py"
    assert app["source_code_path"].endswith(app_source.parent.relative_to(ROOT).as_posix()) and app_source.is_file()


def test_unity_catalog_resources_are_opt_in_and_protected(bundle_modules: dict[str, ModuleType]) -> None:
    resources = bundle_modules["resources"].load_resources(make_bundle("release", manage_unity_catalog="true"))

    assert len(resources.schemas) == 6
    assert not resources.diagnostics.items
    volume = as_dict(resources.volumes["raw_landing_customer_files"])
    assert volume["schema_name"] == "${resources.schemas.raw_landing.name}"
    assert volume["lifecycle"] == {"prevent_destroy": True}
    landing = as_dict(resources.schemas["raw_landing"])
    assert landing["lifecycle"] == {"prevent_destroy": True}
    assert "WRITE_VOLUME" in landing["grants"][0]["privileges"]


def test_unity_catalog_on_prefixed_target_warns(bundle_modules: dict[str, ModuleType]) -> None:
    resources = bundle_modules["resources"].load_resources(make_bundle(manage_unity_catalog=True))

    assert resources.schemas
    assert [item.severity.value for item in resources.diagnostics.items] == ["warning"]


def test_secret_scope_requires_both_key_vault_values(bundle_modules: dict[str, ModuleType]) -> None:
    load = bundle_modules["resources"].load_resources
    vault = {"key_vault_resource_id": "/subscriptions/x/vaults/kv", "key_vault_dns_name": "https://kv.vault.azure.net/"}

    scope = as_dict(load(make_bundle(deployment_name="feat-a", **vault)).secret_scopes["medallion_key_vault"])
    assert scope["backend_type"] == "AZURE_KEYVAULT"
    assert scope["name"] == "medallion-feat-a"
    assert load(make_bundle(key_vault_resource_id="/subscriptions/x")).diagnostics.has_error()


@pytest.mark.parametrize("cluster_id", ["", "0101-abc"])
def test_job_compute_follows_existing_cluster_variable(bundle_modules: dict[str, ModuleType], cluster_id: str) -> None:
    resources = bundle_modules["jobs"].load_resources(make_bundle(existing_cluster_id=cluster_id))
    job = as_dict(resources.jobs["medallion_example"])
    task = job["tasks"][0]

    if cluster_id:
        assert task["existing_cluster_id"] == cluster_id
        assert "job_cluster_key" not in task and "job_clusters" not in job
    else:
        assert task["job_cluster_key"] == "medallion" and "existing_cluster_id" not in task
        cluster = job["job_clusters"][0]["new_cluster"]
        assert cluster["policy_id"] == "${resources.cluster_policies.medallion_job_cluster.id}"
        assert cluster["driver_instance_pool_id"] != cluster["instance_pool_id"]


def test_dev_local_jobs_skip_shared_example(bundle_modules: dict[str, ModuleType]) -> None:
    assert not bundle_modules["jobs"].load_resources(make_bundle("dev_local")).jobs


def test_yaml_resources_are_shared_target_only_and_references_resolve() -> None:
    yaml = pytest.importorskip("yaml")
    bundle = yaml.safe_load((BUNDLE_ROOT / "databricks.yml").read_text(encoding="utf-8"))
    files = sorted(BUNDLE_ROOT.glob("resources/*.yml"))
    assert bundle["include"] == ["resources/*.yml"] and files

    declared: dict[str, set[str]] = {}
    for path in files:
        config = yaml.safe_load(path.read_text(encoding="utf-8"))
        assert set(config) == {"targets"}, f"{path.name}: define resources per shared target"
        assert set(config["targets"]) == {"development", "release"}
        development, release = (config["targets"][target]["resources"] for target in ("development", "release"))
        assert development == release
        for kind, items in development.items():
            declared.setdefault(kind, set()).update(items)

    pools = declared["instance_pools"]
    driver, worker = (development["instance_pools"][key] for key in ("medallion_driver_pool", "medallion_worker_pool"))
    assert driver["azure_attributes"]["availability"] == "ON_DEMAND_AZURE"
    assert worker["azure_attributes"] == {"availability": "SPOT_AZURE", "spot_bid_max_price": -1}
    assert "sql_warehouses" not in declared  # ad-hoc review uses the workspace's default serverless warehouse

    python_sources = "\n".join(path.read_text(encoding="utf-8") for path in BUNDLE_ROOT.glob("*/*.py"))
    assert {"medallion_driver_pool", "medallion_worker_pool"} <= pools
    for kind, key in re.findall(r"\$\{resources\.(instance_pools|sql_warehouses)\.(\w+)\.", python_sources):
        assert key in declared.get(kind, set()), f"{kind}.{key} is referenced from Python but not declared in YAML"

    yaml_sources = "\n".join(path.read_text(encoding="utf-8") for path in files)
    for name in re.findall(r"\$\{var\.(\w+)\}", yaml_sources + python_sources):
        assert name in bundle["variables"], f"undefined bundle variable: {name}"
    for name in set(DEFAULT_VARIABLES) | {"deployment_name"}:
        assert name in bundle["variables"], f"test variable {name} is not a bundle variable"
