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
with `examples/customer_pipeline.json`. Review the
[medallion setup guide](../docs/medallion-guide.md), provision catalogs/schemas and
grants, and adapt the input specification first. Set these environment variables
or equivalent `--var name=value` overrides; IDs and group names are configuration,
not credentials:

```bash
export DATABRICKS_HOST="https://<workspace>.azuredatabricks.net"
export BUNDLE_VAR_existing_cluster_id="<18-lts-cluster-id>"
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
manually dispatched workflow. This repository update does not deploy anything.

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
| `DATABRICKS_CLUSTER_ID` | Existing Unity Catalog-enabled 18 LTS compute |
| `DATABRICKS_ENGINEERING_GROUP` | Group receiving job permissions |

Grant the deployment identity permission to deploy resources and use the run-as
identity; grant the runtime identity access to compute, source data, and tables.
The workflow passes bundle variables directly, checks required values, and
serializes deployments. It no longer fetches long-lived client secrets or rewrites
YAML with `sed`. Application secrets still belong in approved secret facilities.

## Editor support

Open `databricks/` in the Databricks VS Code extension and select an authenticated
workspace/profile and target. Use the repository-root `.venv`; there is no
`databricks/requirements.txt`. Interactive SDK helpers are optional. Databricks
Connect requires its own runtime-compatible environment because it replaces
PySpark; do not add it to the local Spark test environment.
