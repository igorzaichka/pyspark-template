# Dependency maintenance and audit

## Runtime and package boundaries

The deployment target is **Databricks Runtime 18 LTS**, with Spark 4.1 and Scala
2.13. Local tests use Python 3.11–3.13, Java 21, PySpark 4.1.4, and Delta 4.4.1.
PySpark 4.3 is newer but belongs to a different runtime family. Delta's configuration
helper selects `io.delta:delta-spark_4.1_2.13:4.4.1` for Spark 4.1.
See the [Databricks runtime notes](https://docs.databricks.com/aws/en/release-notes/runtime/18)
and [Delta release artifacts](https://github.com/delta-io/delta/releases/tag/v4.4.1).

| Group | Purpose | Install |
| --- | --- | --- |
| Main | Pydantic configuration and dotenv parsing; wheel dependencies | `poetry install --only main` |
| `dev` | Tests, linting, typing, auditing, Markdown checks, license inventory | Installed by default |
| `local-spark` | Local Spark, Delta, pandas, NumPy, and Arrow | `poetry install --with local-spark` |
| `databricks-bundle` | Python resource definitions and their regression tests | `poetry install --only databricks-bundle --no-root` |
| `local-databricks` | SDK notebook helpers and notebook format tooling | `poetry install --with local-databricks,databricks-bundle` |

Only the main group becomes wheel requirements. Do not install local Spark/Delta
over Databricks' managed libraries. The Arrow round-trip test disables fallback
so missing or incompatible pandas/Arrow packages fail visibly. NumPy is pinned to
2.4.6 for Python 3.11 and 2.5.4 for Python 3.12–3.13 because 2.5 requires Python 3.12.
Poetry 2.5.1 and poetry-core 2.5.0 are the build tool versions.

For the complete local suite, include the Python bundle models used by the job
reference regression tests:

```bash
poetry install --with dev,local-spark,databricks-bundle
poetry run python -m pytest
```

pandas is pinned to **2.3.3**, the newest 2.x release. The round-trip test fails
with pandas 3.1.1 and Spark 4.1.4 (`Cannot convert pyarrow.lib.ChunkedArray to
pyarrow.lib.Array`) because pandas 3 backs strings with chunked Arrow arrays that
Spark's pandas-to-Arrow serializer does not accept. Keep this compatibility pin until
a Spark release in the targeted family handles chunked string arrays.

## Repeatable security and license checks

```bash
poetry check --lock
poetry run python -m pip check
make security
poetry run python scripts/audit_dependencies.py --format json --output logs/dependency-audit.json
poetry run python scripts/audit_dependencies.py --format cyclonedx-json --output logs/python-sbom.json
poetry run pip-licenses --format=json --with-urls --output-file=logs/dependency-licenses.json
```

`logs/` is git-ignored local output; reports written there are never committed.

The audit reads every package/version in `poetry.lock`, including optional groups
and Windows/Linux/Python-specific variants. It queries advisories without installing
packages or resolving dependencies again. Additional versions of the same package
produce separate `*.variants-2.json` reports because pip-audit requires one version
per package per scan. Preserve every report. Hash verification remains Poetry's
responsibility during installation; the audit checks package names and versions.

`pip-audit` exits nonzero for findings or scanner errors. CI retains CycloneDX
reports and treats advisory findings as non-blocking; lint, typing, Bandit, tests,
and the 85% branch coverage gate remain blocking. Scan the built Docker image with
Trivy as well: Python advisories do not cover Debian packages or Spark's JVM jars.

```bash
docker build --pull --file Dockerfile.test --tag pyspark-template-tests .
trivy image --scanners vuln --format json --output logs/container-audit.json pyspark-template-tests
```

Use `trivy rootfs` for extracted JARs or CLI binaries; `trivy fs` targets project
manifests and does not establish that those compiled artifacts were analyzed.

## Architecture capability review

| Capability | Dependency or provisioning requirement |
| --- | --- |
| CSV, JSON, Parquet, Delta batch stages | Spark/Delta; no extra Python connector framework |
| Timestamp checkpoints, MERGE, lineage | Existing Spark/Delta APIs and standard library |
| pandas conversion / pandas UDFs | `pandas`, `numpy`, and previously missing `pyarrow` in `local-spark` |
| Unity Catalog governance and publication | Workspace grants and SQL; no extra Python SDK in pipeline code |
| Delta Sharing publication | Operator SQL and configured recipients; no Python sharing client needed |
| JDBC ingestion | Database-specific JVM driver installed on compute, plus approved credential injection |
| Custom API/data source | Connector-specific dependencies, license review, pagination, retries, and cursor guarantees |
| Azure Key Vault | Databricks-backed secret facilities or workload identity; no unused Azure SDK added |
| Quality quarantine, CDC/deletes, late data reconciliation | Still require implementation and source contracts; installing a package does not add them |

Do not add an orchestration framework, MLflow, an HTTP retry library, or cloud SDKs
until a concrete adapter uses them. Databricks jobs already orchestrate this batch
pipeline. Single-writer control, operational monitoring, grants, retention, and
sharing approvals remain deployment responsibilities.

## Upgrade policy

Direct dependencies and pre-commit tools are pinned; `poetry.lock` fixes transitive
versions and artifact hashes. Upgrade Spark within the 4.1 family while targeting
18 LTS. Upgrade the Databricks CLI and `databricks-bundles` together, including the
CLI constraint in `databricks.yml` and pinned setup action in CI. Rebuild the Docker
image and run the complete suite after updates. `.github/dependabot.yml` proposes weekly
Python, GitHub Actions, and Docker update pull requests in repositories that accept pull
requests (forks and adopters); this repository disables pull requests and relies on
Dependabot alerts.

`databricks-bundles` ships the Databricks License rather than an OSI classifier;
its installed `licenses/LICENSE` limits use to Databricks services. The other
direct packages use MIT, BSD, or Apache licenses, including NumPy's listed bundled
license notices. Retain third-party notices when redistributing distributions.
The repository license is in [LICENSE](../LICENSE).
