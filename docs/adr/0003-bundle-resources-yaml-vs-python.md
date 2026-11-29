# 0003 Define bundle resources in YAML by default, in Python when values are computed

Status: Accepted

Date: 2026-11-29

## Context

The Asset Bundle must deploy more than jobs: instance pools, a cluster policy, an app,
an optional Key Vault-backed secret scope and optional Unity Catalog schemas and volumes.
Databricks CLI 1.26.0 accepts every resource type both as YAML (`include: resources/*.yml`)
and as Python (`databricks-bundles` 1.26.0 `load_resources` functions). Both produce the
same configuration tree. Variables, `${resources.*}` references, presets and bundle-level
permissions apply to both. YAML is readable without tooling. Python can loop, branch and
read files, and `pytest` can check it.

Constraints that shape the choice:

- Presets prefix pools, policies, jobs and UC schemas, but not apps, volumes or secret
  scopes (CLI `apply_presets.go`). Unprefixed names collide between deployments.
- App names allow only lowercase letters, digits and hyphens, up to 30 characters.
  Branch-derived deployment labels must be normalized.
- Pipeline configs (`examples/*.json`) are the source of truth for table, checkpoint and
  landing-volume names.
- `dev_local` deployers usually lack the rights to create pools, policies or apps.
- Deployment CI installs only `databricks-bundles`, so resource code cannot import `src/`
  (Pydantic).

## Decision

Use YAML in `databricks/resources/*.yml` for static resources: a fixed shape where only
variables change. Use Python in `databricks/resources/*.py` or `databricks/jobs/*.py` when
the resource needs any of the following:

1. Derived content: it comes from other config (pipeline JSON, `var.spark_conf`).
2. Conditional existence: it exists only when variables are set.
3. Computed names: values need normalization or validation beyond `${...}` interpolation.
4. Conditional structure: it switches between shapes (existing cluster or job cluster).

Applied:

| Resource | Form | Reason |
| --- | --- | --- |
| Driver/worker instance pools | YAML `compute.yml` | Static; only variables change |
| Job cluster policy | Python `cluster_policies.py` | Definition generated from `var.spark_conf` (rule 1) |
| Example job | Python `jobs/medallion.py` | Existing cluster vs pool-backed job cluster (rule 4) |
| Monitor app | Python `apps.py` | Name normalized per deployment; no preset prefix (rule 3) |
| Key Vault secret scope | Python `secret_scopes.py` | Exists only when vault variables are set (rule 2) |
| UC schemas and volumes | Python `unity_catalog.py` | Derived from pipeline configs, opt-in (rules 1–2) |

Shared infrastructure loads only on the `development` and `release` targets. YAML files
declare resources under `targets.<name>.resources` and reuse one definition through an
anchor. Python loaders return nothing for `dev_local`.

Compute: job clusters draw an on-demand driver from one pool and spot workers from
another (`spot_bid_max_price: -1`), because a pool has a single availability type. Losing
the driver fails a run. Spark retries the tasks of an evicted worker. The bundle defines no
SQL warehouse. Pipeline code runs on job compute, and the app calls only the Jobs API. Use
the workspace's default serverless warehouse for ad-hoc Unity Catalog review.

## Alternatives

- **All YAML.** Cannot loop over Spark settings or pipeline configs, normalize app
  names, or skip resources when variables are unset. That logic would move into CI scripts.
- **All Python.** Hides plain, static settings behind code and gains nothing for pools.
- **`sql/bootstrap.sql` only for UC objects.** Stays the default. It is simpler and safe
  for prefixed targets. Bundle ownership is opt-in for teams that want grants in code.
- **SQL warehouse for the app.** A PRO warehouse costs more per DBU than job compute.
  The app needs no SQL to show run state.

## Consequences

- Reviewers check one rule. A static resource is a YAML diff. A Python resource is
  justified by one of the rules above and covered by `tests/test_bundle_resources.py`.
- Cross-format references (`${resources.instance_pools.*}` from Python) are checked by a
  test, because neither format alone validates them before `bundle validate`.
- Bundle-managed UC schemas are incompatible with name prefixes: fixed pipeline names
  would not match prefixed schemas. `manage_unity_catalog` warns outside `release`.
- Spot evictions can lengthen runs. Raise the worker pool capacity or switch its
  availability to `ON_DEMAND_AZURE` for deadline-critical pipelines.
- Shared targets need a deploying identity that can create pools, cluster policies
  (workspace admin) and apps.
