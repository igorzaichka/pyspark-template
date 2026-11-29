# Databricks setup

## Tooling and runtime

Use Databricks CLI **1.26.0**, Poetry **2.5.1**, and Unity Catalog-enabled
**Databricks Runtime 18 LTS** compute. The CLI is a separate executable, not the
legacy Python `databricks-cli` package. Install it using the
[official instructions](https://docs.databricks.com/aws/en/dev-tools/cli/install).

From the repository root:

```bash
poetry config virtualenvs.in-project true
poetry install --with dev,local-spark,databricks-bundle,local-databricks
databricks version
```

The bundle loads Python resource definitions from `../.venv`. Deployment-only CI
installs `--only databricks-bundle --no-root`; it does not download a local Spark
engine. The application wheel uses Databricks' managed Spark/Delta libraries.
See [dependency groups and audit commands](../docs/dependencies.md).

## Configure and validate

The shared `medallion_example` job installs the wheel and calls the thin notebook
with `examples/customer_pipeline.json`. By default it runs on a job cluster with an
on-demand driver and spot workers drawn from bundle-managed pools; set
`existing_cluster_id` to reuse an all-purpose cluster instead. Review the
[medallion setup guide](../docs/medallion-guide.md), provision catalogs/schemas and
grants, and adapt the input specification first. Set these environment variables
or equivalent `--var name=value` overrides; IDs and group names are configuration,
not credentials:

```bash
export DATABRICKS_HOST="https://<workspace>.azuredatabricks.net"
# Optional: reuse an all-purpose cluster instead of the pool-backed job cluster.
# export BUNDLE_VAR_existing_cluster_id="<18-lts-cluster-id>"
export BUNDLE_VAR_run_as_service_principal="<runtime-principal-application-id>"
export BUNDLE_VAR_engineering_group="<workspace-engineering-group>"
export BUNDLE_VAR_deployment_name="<branch-or-team-label>"
export BUNDLE_VAR_environment=dev
databricks auth login --host "$DATABRICKS_HOST"
poetry build --format wheel
cd databricks
databricks bundle validate --target development
```

Use PowerShell's `$env:NAME="value"` syntax on Windows. Validation requires access
to the selected workspace. The default `dev_local` target loads only definitions
under `dev_local_jobs/`; it is intentionally empty until you add local jobs.
Use `development` or `release` for the shared example. Jobs queue runs and allow
one concurrent run; also serialize other jobs writing the same pipeline tables.

## Resources

[ADR 0003](../docs/adr/0003-bundle-resources-yaml-vs-python.md) sets the rule: static
resources are YAML in `resources/*.yml`; resources computed from variables or pipeline
configs are Python in `resources/*.py` and `jobs/*.py`. Shared infrastructure is deployed
only by `development` and `release`; `dev_local` stays limited to personal jobs.

| Resource | Definition | Default | Notes |
| --- | --- | --- | --- |
| Driver pool `medallion_driver_pool` | `resources/compute.yml` | on | On-demand VMs; idle VMs stop after 15 minutes |
| Worker pool `medallion_worker_pool` | `resources/compute.yml` | on | Spot VMs, `spot_bid_max_price: -1` |
| Policy `medallion_job_cluster` | `resources/cluster_policies.py` | on | Fixes DBR, pools, dedicated access mode, `var.spark_conf` |
| Job `medallion_example` | `jobs/medallion.py` | on | Job cluster under the policy, or `existing_cluster_id` |
| App `medallion_monitor` | `resources/apps.py` | on, stopped | Jobs API runs view and run-now; no SQL warehouse |
| Secret scope `medallion_key_vault` | `resources/secret_scopes.py` | off | Set `key_vault_resource_id` and `key_vault_dns_name` |
| UC schemas and volumes | `resources/unity_catalog.py` | off | Set `manage_unity_catalog=true`, release only |

Cost and access notes:

- The bundle creates no SQL warehouse. Pipeline code runs on job compute. For ad-hoc
  Unity Catalog review, use the workspace's default serverless warehouse.
- Pools keep no idle VMs (`min_idle_instances: 0`). Size them with
  `driver_pool_max_capacity` and `worker_pool_max_capacity`; one driver is used per
  concurrent job cluster.
- The app is created without compute, so it costs nothing until started. Start it, which
  deploys the source and bills app compute, with
  `databricks bundle run medallion_monitor --target development`. Stop it in the Apps UI.
  App names are not prefixed, so the name includes the deployment label.
- Cluster policy creation requires a workspace admin. Pool and app creation require the
  matching entitlements. The cluster policy grants `CAN_USE` explicitly, because
  bundle-level permissions do not cover policies.
- A Key Vault-backed scope requires a vault using the **Vault access policy** permission
  model, and a creator with Key Vault Contributor, Contributor or Owner on the vault.
  Create it with Microsoft Entra ID credentials (for example `az login` and
  `DATABRICKS_AUTH_TYPE=azure-cli`). If GitHub OIDC deployments cannot create it, create
  it once and bind it: `databricks bundle deployment bind medallion_key_vault <scope> -t <target>`.
- Bundle-managed UC schemas and volumes use `prevent_destroy`. Name prefixes would rename
  schemas away from the fixed names in pipeline configs, so enable them only on
  `release`. Bind objects that `sql/bootstrap.sql` already created. Keep every grant on
  those schemas in code.

## Direct deployment

`bundle.engine: direct` explicitly calls Databricks APIs without Terraform. The
pinned CLI supports automatic migration of existing Terraform-backed bundle state.
For existing deployments, retain the same bundle name, target, workspace root path,
and development label before migrating. Review removed configuration fields:
the direct engine resets them to defaults. See
[the migration guide](https://docs.databricks.com/aws/en/dev-tools/bundles/direct).

After validation, operators can review a plan and deploy:

```bash
databricks bundle plan --target development
databricks bundle deploy --target development
```

These commands change workspace resources only when run by an operator or the
manually dispatched workflow.

## GitHub deployment workflow

The manual workflow installs the pinned CLI and uses
[GitHub OIDC federation](https://docs.databricks.com/aws/en/dev-tools/auth/provider-github).
Configure a service-principal federation policy for each protected GitHub
environment, then add these GitHub environment variables:

| Variable | Value |
| --- | --- |
| `DATABRICKS_HOST` | Workspace HTTPS URL |
| `DATABRICKS_CLIENT_ID` | Deployment service principal application ID |
| `DATABRICKS_RUN_AS_CLIENT_ID` | Runtime service principal application ID |
| `DATABRICKS_CLUSTER_ID` | Optional all-purpose 18 LTS cluster; empty uses the job cluster |
| `DATABRICKS_ENGINEERING_GROUP` | Group receiving job permissions |

Grant the deployment identity permission to deploy resources and use the run-as
identity; grant the runtime identity access to compute, source data, and tables. Shared targets
also create pools, a cluster policy and an app, so the deployment identity needs those
rights (cluster policies: workspace admin).
The workflow passes bundle variables directly, checks required values, and
serializes deployments. It authenticates through OIDC, so no long-lived client
secret is stored. Application secrets still belong in approved secret facilities.

## Editor support

Open `databricks/` in the Databricks VS Code extension and select an authenticated
workspace/profile and target. Use the repository-root `.venv`; there is no
`databricks/requirements.txt`. Interactive SDK helpers are optional. Databricks
Connect requires its own runtime-compatible environment because it replaces
PySpark; do not add it to the local Spark test environment.
