# Dependency audit: 2026-11-15

## Outcome

All **128 package versions in `poetry.lock`** were audited, including optional
Databricks tooling, Linux/Windows dependencies, and both NumPy variants:
**zero known Python advisories**. The previous installed-environment scan reported
78 advisories in 14 packages. The final installed environment and isolated Poetry
tooling also returned zero known advisories; pip reports no broken requirements.

The wider container/JVM scan still has findings. A clean Python package audit
does not establish that bundled Java libraries or the operating system are clean.
No vulnerability ignores were added.

## Updates and compatibility decisions

| Area | Updated selection |
| --- | --- |
| Databricks target | Runtime 18 LTS, Spark 4.1 family, Scala 2.13 |
| Local engines | PySpark 4.1.4, Delta 4.4.1 with Spark-specific Maven artifacts |
| Data conversion | pandas 2.3.3, PyArrow 26.0.1; NumPy 2.4.6 on Python 3.11 and 2.5.4 on Python 3.12–3.13 |
| Configuration | Pydantic 2.14.3, pydantic-settings 2.16.3, python-dotenv 1.2.4 |
| Deployment | CLI/databricks-bundles 1.26.0, SDK 0.166.0, nbformat 5.11.1 |
| Build | Poetry 2.5.1, poetry-core 2.5.0, pip 26.3 |
| Quality tooling | Ruff 0.17.5, mypy 2.4.1, SQLFluff 4.5.0, pytest 9.2.0, pytest-cov 7.1.0 |

Other direct development packages and transitive dependencies were refreshed in
the lockfile. Previously affected packages now include certifi 2026.10.23,
filelock 4.2.10, idna 3.20, msgpack 1.2.4, pyasn1 0.6.5, Pygments 2.21.0,
requests 2.34.2, urllib3 2.8.0, and virtualenv 21.15.6. The unused direct setuptools
requirement was removed.

PySpark stays in the runtime's 4.1 family. pandas 3.1.1 failed the new Arrow
round-trip regression with `Cannot convert pyarrow.lib.ChunkedArray to
pyarrow.lib.Array`; pandas 2.3.3 passed. These are compatibility constraints,
not overlooked upgrades. See [the dependency guide](dependencies.md) for upstream
references, installation commands, and the architecture capability review.

Spark/Delta/Arrow and deployment SDKs are now separate optional groups. The wheel
declares only the three configuration dependencies and uses Databricks-managed
Spark/Delta. PyArrow, local Markdown checks, and license inventory tooling fill
actual gaps; unused connector frameworks and cloud SDKs were not added.

## Wider security scan

Trivy 0.76.2 scanned the final Linux test image, actual Delta Maven downloads, and
the official Linux CLI binary. Counts below are package/advisory instances;
copies and shaded dependencies can repeat an advisory. Do not add rows together
to infer a count of unique vulnerabilities.

| Target | Findings | Detail |
| --- | --- | --- |
| Final image: Debian 13.7 | 212 | 1 critical, 47 high, 89 medium, 70 low, 5 unknown; no fixed Debian versions reported |
| Final image: bundled Spark JVM libraries | 183 | 3 critical, 82 high, 93 medium, 5 low; 175 instances list upstream fixes |
| Final image: embedded Python SBOM content | 3 | setuptools 70.3.0 attribution: 1 high, 1 medium, 1 low |
| Downloaded Delta JVM dependency set | 67 | 30 high, 36 medium, 1 low; all list upstream fixes |
| Databricks CLI 1.26.0, Linux binary | 0 | 84 embedded Go package records analyzed |

The image has **398 instances covering 208 unique advisory IDs**. Applying Debian
updates and upgrading global pip removed nine instances from the initial image
scan: three zlib findings and six pip findings.

Remaining actions follow the component's owner:

- **Spark/Delta distributions:** obtain compatible upstream releases containing
  patched Netty, Jackson, Log4j, Hadoop/shaded dependencies, Derby, and other
  flagged JARs. Critical image findings include Netty `CVE-2026-75595` and Derby
  `CVE-2022-46337`. Replacing individual shaded JARs is not a verified runtime fix.
- **Debian/OpenJDK:** rebuild when distribution fixes become available. The
  critical OpenJDK finding is `CVE-2026-114820`; this scan reports no fixed Debian
  package version.
- **Embedded Python SBOMs:** review the setuptools 70.3.0 component reported in
  bundled BOM metadata. The final Python environment does not install that
  setuptools distribution; the installed-package audit cannot establish whether
  all embedded seed/build content is affected. These findings remain visible.
- **Databricks:** confirm the selected workspace's current 18 LTS maintenance
  build and vendor security fixes. The local Docker findings do not inventory a
  managed Databricks cluster; no workspace or credentials were inspected.

## Deployment and automation

Bundles explicitly select `engine: direct`, pin the matching CLI, and point Python
resource loading at the repository `.venv`. Manual deployment CI installs the CLI,
uses GitHub OIDC, checks environment variables, and serializes deployments.
Hard-coded secret retrieval, unsupported placeholder rewriting, and unused
warehouse lookup were removed. Existing deployments must preserve their workspace
root before state migration; see [Databricks setup](../databricks/README.md).

CI actions use verified immutable revisions. Quality CI now runs Bandit and real
SQL-directory linting, retains full-lockfile CycloneDX reports, and has read-only
repository permissions. Dependabot proposes weekly Python/action/Docker updates.
The audit remains advisory in CI, as required by the project rules.

## Verification and retained evidence

- Final Linux Docker run after independent review: **147 passed in 114.03 seconds; 95.81% coverage** with
  branch measurement enabled.
- Arrow regression: failed with pandas 3.1.1, passed with pandas 2.3.3.
- Audit batching regression: failing-before test verifies all platform/version
  variants are scanned without duplicate-package requirements; scanner exit
  statuses propagate.
- Ruff lint/format, mypy (39 files), Bandit, SQLFluff, Markdown checks, wheel build,
  `poetry check --lock`, and `pip check` passed. Poetry emits existing metadata
  deprecation warnings for the legacy `[tool.poetry]` metadata format.
- actionlint 1.7.12 and zizmor 1.32.0 pedantic/offline scan: no findings. CLI 1.26.0
  schema validation and Python job loading/serialization passed offline.
- License metadata covers all 128 locked versions. `databricks-bundles` uses the
  Databricks License; the repository has no declared license.

Ignored local evidence is retained under `logs/`: `dependency-audit-lock*.json`,
`dependency-audit-installed.json`, `dependency-audit-tooling.json`,
`dependency-sbom*.json`, `dependency-license-inventory.csv`,
`container-dependency-audit-final.json`, `container-vulnerability-inventory.csv`,
`delta-jvm-security-audit.json`, `scanner-output/databricks-cli-linux.json`, and
`docker-pytest-final.log`. Workspace validation, migration, deployment, and job
execution were not performed.

## Independent Astra review

The final review found two defects, both corrected with failing-before regression
tests: the absolute workspace notebook reference retained a source `.py` extension,
and bronze hashes serialized timestamp payloads at millisecond precision, which
could produce different winners for reversed input. The job now references the
extensionless imported notebook. Hashing explicitly uses UTC and six-digit
precision for both timestamp types; existing bronze tables need the rebuild
described in the [medallion guide](medallion-guide.md#deployment-and-sharing).

The review run includes the optional bundle models and synced job/notebook files
in Docker and CI. Its exact rebuilt image was rescanned with the same 398-instance
result. Follow-up evidence is in `logs/ASTRA_FINAL_REVIEW.md`,
`logs/astra-review-docker-pytest.log`, and `logs/astra-review-container-audit.json`.
