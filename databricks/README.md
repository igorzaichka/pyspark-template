# Databricks set-up

## Medallion example

The shared job `medallion_example` builds/installs the project wheel and launches
`notebooks/example_pipeline.py` with the synced JSON configuration. All business
logic lives in `src/`; one run executes raw, bronze, and optional silver/gold stages.

Review [the setup guide](../docs/medallion-guide.md), bootstrap catalogs/schemas,
upload your source CSV, and adapt `examples/customer_pipeline.json` before running.
Configure the workspace, service principal, and permission placeholders in
`databricks.yml` for the selected target. Supply a Unity Catalog-enabled DBR 17.3 LTS
cluster. From an activated Poetry environment and the repository root:

```bash
poetry build --format wheel
cd databricks
databricks bundle validate -t development -v existing_cluster_id=<cluster-id>
```

Validation is read-only. Deployment and running the shared job are separate operator
actions. The default `dev_local` target intentionally loads only developer-local
job definitions; select `development` or `release` for the shared example.
The job has no schedule, queues runs, and sets `max_concurrent_runs=1`; serialize
other jobs writing the same pipeline tables as well.

## Set-up dev-local

### General Instructions

1. **Install Python**
Download and install Python from [Python Downloads](https://www.python.org/downloads/).
2. **Install Databricks CLI**
Follow the guide to install the Databricks CLI: [Install Databricks CLI](https://docs.databricks.com/dev-tools/cli/install.html). Configure it using:

```bash
databricks configure --host https://<your-workspace-id>.azuredatabricks.net
```

Generate and provide a token from [Databricks PAT](https://docs.databricks.com/dev-tools/auth/pat.html).
3. **Install Dependencies**
Refer to the [Setup development environment](../README.md) for instructions on installing project dependencies.

1. **Validate databricks bundles**
Run the following commands:

```bash
cd databricks
databricks bundle validate
```

For more details, visit [Databricks Bundle Commands](https://docs.databricks.com/aws/dev-tools/cli/bundle-commands.html).

### VSCode Extension for Databricks

1. **Install VSCode Extension**
Install the Databricks VSCode extension by following the instructions provided here: [Databricks VSCode Extension](https://docs.databricks.com/aws/en/dev-tools/vscode-ext.html).

2. **Configure Project**
Open the `databricks` folder from your repository in VSCode as the project directory.

3. **Set Target**
Configure the target environment to `dev_local` within the VSCode Databricks extension settings.

4. **Authentication**
Create a profile for authentication. Use the host URL `https://<your-workspace-id>.azuredatabricks.net`
Choose the authentication type that best suits your needs.

5. **Activate Virtual Environment and Install Dependencies**
Activate your Python virtual environment and install the necessary dependencies from databricks/requirements.txt

### Other tools

For other IDEA tools use - <https://docs.databricks.com/en/dev-tools/databricks-connect/python>

## databricks.bundles.jobs classes

To get the understanding about databricks.bundles.jobs data classes and attributes/values that can be used for the Job creation follow the steps:

1. In your local environment go to /.venv/lib/python[version]/site-packages/databricks/bundles/jobs/_models/job.py
2. Follow the references for the classes and attributes
