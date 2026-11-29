# PySpark Medallion Template

Batch PySpark/Delta medallion pipeline template (raw → bronze → silver → gold) for
**Azure Databricks Runtime 18 LTS** (Spark 4.1), deployed with Databricks Asset Bundles.

- **For**: data engineering teams starting a Databricks pipeline repository.
- **Solves**: a tested pipeline skeleton, quality tooling, and bundle deployment out of the box,
  instead of assembling them per project.

## Highlights

- **Tested medallion stages**: append-only raw ingestion, bronze consolidation by business key,
  silver SSOT and gold marts; separate Delta checkpoints per stage and idempotent Delta merges.
- **Local testing**: local Spark + Delta test suite (≥85% branch coverage) and a Linux Docker test runner.
- **Asset Bundle**: Python-defined jobs, pool-backed job clusters (on-demand driver, spot workers),
  a cluster policy, optional Key Vault-backed secret scope and Unity Catalog schemas/volumes, and a
  monitor app ([ADR 0003](docs/adr/0003-bundle-resources-yaml-vs-python.md)).
- **CI/CD**: GitHub Actions with SHA-pinned actions; manual bundle deployment through GitHub OIDC federation.
- **Quality tooling**: Ruff, mypy, Bandit, SQLFluff, PyMarkdown, pip-audit, pre-commit.

## Prerequisites

- Python **3.11–3.13**
- Java **21** (PySpark/Py4J gateway)
- Poetry **2.5.1**
- Git; optional Docker (Linux containers) for `make test-docker`
- For deployment: Databricks CLI **1.26.0** and an Azure Databricks workspace with Unity Catalog

Platform limits:

- Deployment configuration is Azure-specific (`azure_attributes`, Azure Key Vault-backed secret scope).
- Local Spark on native Windows is not supported for the test suite (it needs Hadoop Windows tooling).
  Use WSL or `make test-docker`.

## Quickstart

1. Clone the repository:

    ```bash
    git clone https://github.com/igorzaichka/pyspark-template.git
    cd pyspark-template
    ```

2. Keep the virtual environment in the repository (the bundle loads `.venv`):

    ```bash
    poetry config virtualenvs.in-project true
    ```

3. Install dependencies:

    ```bash
    poetry install --with dev,local-spark,databricks-bundle
    ```

4. Install the Git hooks:

    ```bash
    poetry run pre-commit install
    ```

5. Run format, lint, and tests (or the Linux container suite with `make test-docker`):

    ```bash
    make all
    ```

6. Run the example pipeline. `examples/customer_pipeline.json` reads a Unity Catalog Volume and
   writes three-part Unity Catalog tables, so run it on Databricks or in an environment with access to
   those catalogs and Volumes:

    ```bash
    poetry run python -m src.main --config examples/customer_pipeline.json
    ```

    Standalone Spark has no Unity Catalog; for local experiments, point the config at local paths and
    `spark_catalog.default.<table>` destinations ([medallion guide](docs/medallion-guide.md#set-up-and-run)).

7. Deploy to Databricks: see [databricks/README.md](databricks/README.md).

## Make targets

| Target | Description |
| --- | --- |
| `make help` | List targets |
| `make format` | Ruff auto-fix and format `src`, `tests`, `scripts` |
| `make lint` | Ruff check on `src`, `tests`, `scripts`; mypy also on `databricks/resources`, `databricks/jobs` |
| `make typecheck` | mypy only |
| `make test` | pytest with coverage (fails below 85% branch coverage) |
| `make test-docker` | Build `Dockerfile.test` and run the suite in a Linux container |
| `make audit` | pip-audit every package version in `poetry.lock`, incl. optional and platform-specific groups |
| `make security` | Runs `audit` first and stops on findings, then Bandit on `src` |
| `make all` | `format` + `lint` + `test` |

CI additionally runs a Ruff format check, SQLFluff, PyMarkdown, Bandit, an advisory dependency
audit (findings do not block), and a wheel build.

## Adopting the template

- Rename the bundle `medallion_template` in [databricks/databricks.yml](databricks/databricks.yml)
  before the first deployment (the name is part of the workspace path and deployment state).
- Set the project `name`, `description`, and `authors` in [pyproject.toml](pyproject.toml).
- Fill the tag placeholders (`owner`, `cost_center`, …) in the `development` and `release` targets of
  `databricks/databricks.yml`.
- Replace [examples/customer_pipeline.json](examples/customer_pipeline.json) with your source, tables,
  keys, and ordering; adapt [src/pipelines/customers.py](src/pipelines/customers.py) to your domain.
- Adapt catalogs, schemas, and volumes in [sql/bootstrap.sql](sql/bootstrap.sql).

## Safety

- Deploying creates billable Azure/Databricks resources. Pools keep no idle VMs, the monitor app is
  created stopped, and spot workers can be evicted.
- Shared targets (`development`, `release`) create a cluster policy, which needs workspace admin rights.
- Never commit secrets. Store them in Azure Key Vault.
- Review `databricks bundle plan` before `databricks bundle deploy`.

## Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md): context, codemap, flows, invariants
- [docs/README.md](docs/README.md): index of guides and references
- [docs/adr/](docs/adr/): architecture decision records
- [databricks/README.md](databricks/README.md): bundle setup, resources, and deployment
- [AGENTS.md](AGENTS.md): rules for AI coding assistants
- [CONTRIBUTING.md](CONTRIBUTING.md): development workflow and PR process
- [SECURITY.md](SECURITY.md): report vulnerabilities through GitHub private vulnerability reporting

Folder guides: [src/](src/README.md), [tests/](tests/README.md), [sql/](sql/README.md),
[scripts/](scripts/README.md), [examples/](examples/README.md).

## Medallion batch example

The template includes append-only raw ingestion, bronze consolidation by business
key, centrally owned silver SSOT objects, and product-owned gold marts. Gold may
consume bronze directly. Separate Delta checkpoints track ingestion and processing;
retries use at-least-once raw delivery and deterministic bronze merges.

Start with [ARCHITECTURE.md](ARCHITECTURE.md) and the
[batch medallion guide](docs/medallion-guide.md). Configure
[`examples/customer_pipeline.json`](examples/customer_pipeline.json), review
[`sql/bootstrap.sql`](sql/bootstrap.sql), and launch the thin Databricks notebook.
Delta Sharing provisioning is an explicit operator step documented in
[`docs/delta-sharing.md`](docs/delta-sharing.md).

## Local development setup

### Install Java

```bash
# Linux (Ubuntu/Debian, including WSL)
sudo apt-get update
sudo apt-get install -y openjdk-21-jdk

# macOS
brew install openjdk@21

# Verify installation
java -version
```

### Install Poetry

```bash
python -m pip install poetry==2.5.1
```

### Optional dependency groups

```bash
# Bundle authoring and interactive Databricks tooling:
poetry install --with dev,local-spark,databricks-bundle,local-databricks
```

See [dependency groups, lockfile audits, and connector requirements](docs/dependencies.md).
The deployed wheel uses Databricks Runtime 18 LTS libraries; local Spark and
deployment tools are optional dependency groups.

### Virtual environment

```bash
poetry env activate
# Run the activation command printed above, or use `poetry run <command>`.
```

### Environment variables

Copy `.env.example` to `.env` and fill in values for local development:

```bash
cp .env.example .env
```

See [src/config/settings.py](src/config/settings.py) for all configuration options.
Secrets (API keys, database credentials, service principal IDs) must **not** go in `.env`
— store them in Azure Key Vault and inject them via the CI/CD pipeline or Databricks cluster config.

## Project structure

```text
src/                        # All pipeline logic (packaged as the wheel)
  main.py                   # CLI entry point: starts Spark, runs a configured pipeline
  config/settings.py        # Pydantic settings (env vars / .env)
  spark/session.py          # Local Delta-enabled session or Databricks session reuse
  readers/                  # batch_reader.py, csv_reader.py (explicit schemas)
  transformations/          # bronze.py, marts.py, example.py (DataFrame API only)
  writers/                  # delta_writer.py (paths), catalog_writer.py (Unity Catalog tables)
  pipelines/                # models, checkpoints, raw, bronze, runner, customers example
tests/                      # pytest suite, session-scoped `spark` fixture in conftest.py
examples/                   # Nonsecret pipeline JSON specifications
sql/                        # bootstrap.sql (admin setup), example.sql; linted by SQLFluff
scripts/                    # audit_dependencies.py (lockfile audit)
tools/                      # harden_github.sh (repository settings)
docs/                       # Guides, references, ADRs (docs/adr/)
databricks/                 # Databricks Asset Bundle
  databricks.yml            # Bundle, variables, targets
  jobs/                     # Shared jobs (Python)
  dev_local_jobs/           # Personal dev_local jobs (empty by default)
  resources/                # Pools (YAML); policy, app, secret scope, UC objects (Python)
  apps/medallion_monitor/   # Monitor app source
  notebooks/                # Thin notebook launchers over src/
.github/workflows/          # PR quality checks, manual bundle deployment
Dockerfile.test             # Linux test image
```

## Code quality and style

### Python tools

| Tool | Purpose | Config |
| --- | --- | --- |
| [Ruff](https://docs.astral.sh/ruff/) | Linting + formatting + import sorting | [pyproject.toml](pyproject.toml) |
| [mypy](https://github.com/python/mypy) | Static type checking of `src`, `tests`, `scripts`, `databricks/resources`, `databricks/jobs` (annotated defs required) | [pyproject.toml](pyproject.toml) |
| [Bandit](https://github.com/PyCQA/bandit) | Security linting of `src` | [pyproject.toml](pyproject.toml) |
| [pip-audit](https://github.com/pypa/pip-audit) | Dependency vulnerability scanning via `scripts/audit_dependencies.py` | — |

### SQL and Markdown tools

| Tool | Purpose | Config |
| --- | --- | --- |
| [SQLFluff](https://github.com/sqlfluff/sqlfluff) | SQL linter/formatter (Databricks dialect) | [pyproject.toml](pyproject.toml) |
| [PyMarkdown](https://github.com/jackdewinter/pymarkdown) | Markdown linter | [pyproject.toml](pyproject.toml) |

### Pre-commit hooks

Hooks lint, format, and check files before each commit:

```bash
poetry run pre-commit install
poetry run pre-commit run --all-files  # Run all hooks on all files
```

## Running tests

### Full test suite with coverage

```bash
poetry run pytest
```

Coverage is reported in the terminal; the run fails below 85% branch coverage. CI additionally writes
`coverage.xml` and `junit/test-results.xml`:

```bash
poetry run python -m pytest --cov-report=xml:coverage.xml --junitxml=junit/test-results.xml
```

### Linux Docker container

With Docker running Linux containers, build and run the complete suite:

```bash
docker build --pull --file Dockerfile.test --tag pyspark-template-tests .
docker run --rm pyspark-template-tests
# Or, with make installed:
make test-docker
```

The image includes Python 3.12, Java 21, and main/dev/local-spark/databricks-bundle dependencies from `poetry.lock`.
Tests run as a nonroot user with the same 85% coverage requirement. Source code is
copied into the image; rebuild after changes. No host Python, Java, or Ubuntu
distribution is required. New containers need network access to download Delta JVM dependencies from Maven.
To run a focused test, use `docker run --rm pyspark-template-tests python -m pytest tests/test_pipelines.py`.

Docker Desktop on Windows may use its own WSL 2 backend internally; the container
does not use your Ubuntu distribution. See [Docker's backend documentation](https://docs.docker.com/desktop/features/wsl/).

### Test setup

- `tests/conftest.py` provides a session-scoped `spark` fixture: one local Spark session is shared by
  the whole test run.
- The session comes from `create_spark_session` in `src/spark/session.py`, which builds a local
  Delta-enabled session with `SparkSession.builder.master("local[*]")`.
- Databricks environment variables are removed before session creation to force local mode.

See [tests/README.md](tests/README.md) for the test layout.

## Troubleshooting

### "PySpark requires Java to be installed"

Install Java 21 (see [Install Java](#install-java)) and check `java -version`.

### mypy type errors

Ensure all functions have parameter and return type annotations:

```python
def my_function(arg: str) -> None:
    """Do something."""
```

### Pre-commit hook failures

Run auto-fix hooks:

```bash
make format
poetry run pre-commit run --all-files
```

## Contributing, security, license

- [CONTRIBUTING.md](CONTRIBUTING.md): development workflow, branching strategy, conventions, and PR process.
- [SECURITY.md](SECURITY.md): report vulnerabilities through GitHub private vulnerability reporting.
- See [LICENSE](LICENSE).

## Additional resources

- [Apache Spark Documentation](https://spark.apache.org/docs/latest/)
- [PySpark API Documentation](https://spark.apache.org/docs/latest/api/python/)
- [Azure Databricks Documentation](https://learn.microsoft.com/en-us/azure/databricks/)
