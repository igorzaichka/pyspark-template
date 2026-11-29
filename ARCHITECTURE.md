# Architecture

## Purpose

This repository is a batch PySpark/Delta template for Databricks data teams. It separates append-only raw history,
bronze consolidation, centrally owned silver SSOT objects and product-owned gold marts. It provides an initial
pipeline and examples; production source contracts, catalog permissions and sharing are operator responsibilities.

## Context

```mermaid
flowchart LR
  teams(["Data teams<br/>[people]<br/>own layer contracts"]):::person
  source["Source systems<br/>[files/JDBC]<br/>business records"]:::external
  pipeline["Medallion template<br/>[PySpark system]<br/>batch processing"]:::container
  consumer["Product consumers<br/>[SQL/BI]<br/>read catalog outputs"]:::external
  recipient["External recipients<br/>[Delta Sharing]<br/>approved access"]:::external
  teams -->|"configure and run Python jobs"| pipeline
  pipeline -->|"reads source records"| source
  consumer -->|"queries Delta tables via SQL"| pipeline
  recipient -.->|"planned: reads operator-authorized shares"| pipeline
  classDef person fill:#08427b,color:#fff,stroke:#052e56
  classDef container fill:#1168bd,color:#fff,stroke:#0b4884
  classDef external fill:#999,color:#fff,stroke:#6b6b6b
```

External publication is a provisioning boundary. Running a pipeline does not grant recipients access.

## Containers

```mermaid
flowchart LR
  batch["Batch process<br/>[Python/Spark]<br/>runs batch stages"]:::container
  raw[("Raw tables<br/>[UC Delta]<br/>source history")]:::store
  bronze[("Bronze tables<br/>[UC Delta]<br/>consolidated records")]:::store
  silver[("Silver tables<br/>[UC Delta]<br/>company objects")]:::store
  gold[("Gold tables<br/>[UC Delta]<br/>product marts")]:::store
  state[("Checkpoint table<br/>[UC Delta]<br/>stage watermarks")]:::store
  batch -->|"appends payload and metadata"| raw
  batch -->|"reads history; merges or overwrites"| bronze
  batch -->|"reads bronze; overwrites SSOT"| silver
  batch -->|"reads bronze or silver; overwrites marts"| gold
  batch -->|"reads and commits stage cursors"| state
  classDef container fill:#1168bd,color:#fff,stroke:#0b4884
  classDef store fill:#1168bd,color:#fff,stroke:#0b4884
```

One Python process orchestrates stages; layers are governed stores, not separate application services.
Read dependencies are described on the write edges; they do not imply database-to-database execution.

| Container | Tech | Responsibility | Owns data |
| --- | --- | --- | --- |
| Batch process | Python, Spark, Delta | Execute stages and optional publications | No independent durable state |
| Raw tables | Unity Catalog Delta | Immutable ingestion history | Source payload, batch metadata |
| Bronze tables | Unity Catalog Delta | Source normalization and consolidation | Latest record per configured key |
| Silver tables | Unity Catalog Delta | Standard company objects | Central team's SSOT outputs |
| Gold tables | Unity Catalog Delta | Product-specific marts | Product team's outputs |
| Checkpoint table | Unity Catalog Delta | Durable progress after target commit | Pipeline/stage timestamp and run ID |

## Components

None — the codemap and runtime flows describe the small process without a separate component diagram.

## Codemap

- `src/main.py`: application entry point; starts Spark and dispatches opt-in configured pipeline execution.
- `src/config/`: Pydantic application settings; nonsecret environment configuration.
- `src/spark/session.py`: local Delta-enabled Spark creation and Databricks active-session reuse.
- `src/pipelines/models.py`: source schema, three-part table names, keys and version ordering contracts.
- `src/pipelines/checkpoints.py`: checkpoint protocol and Delta implementation for raw/bronze watermarks.
- `src/pipelines/raw.py`, `bronze.py`: ingestion and consolidation; each commits its cursor after its target.
- `src/pipelines/runner.py`: raw/bronze execution followed by optional injected silver/gold transforms.
- `src/pipelines/customers.py`: example domain wiring for the generic runner.
- `src/readers/`: explicitly schematized sources and Unity Catalog table reads.
- `src/transformations/`: DataFrame-only normalization, deduplication and example SSOT/mart logic.
- `src/writers/`: separate filesystem Delta APIs and Unity Catalog table APIs.
- `examples/`: nonsecret example pipeline configuration, to customize for real source data.
- `sql/`: operator bootstrap statements; SQL is not executed implicitly by the runner.
- `docs/delta-sharing.md`: operator-managed share and recipient examples.
- `databricks/`: Asset Bundle, jobs, shared resources (`resources/`: YAML static, Python computed; see ADR 0003), monitor app and thin notebook entry points; deployment placeholders need operator values.
- `tests/`: unit and local Delta integration tests, including checkpoint failures and replay.
- `Dockerfile.test`, `.dockerignore`: Linux test image with Java/Python and a restricted build context.

Start with pipeline configuration and the runner, then follow raw and bronze orchestration to the I/O boundaries.
See the [medallion design](docs/architecture/medallion-design.md) for design alternatives and ownership.

## Key flows

```mermaid
sequenceDiagram
  participant Job as Batch process
  participant State as Checkpoint table
  participant Source as Source reader
  participant Raw as Raw Delta table
  participant Bronze as Bronze Delta table
  Job->>State: Read raw watermark
  Job->>Source: Read explicit schema within (lower, upper]
  Job->>Raw: Append payload with batch metadata
  Raw-->>Job: Target commit succeeds
  Job->>State: Commit raw watermark and run ID
  Job->>Raw: Read bronze input history or increment
  Job->>Bronze: Normalize, deduplicate, merge or overwrite
  Bronze-->>Job: Target commit succeeds
  Job->>State: Commit bronze watermark and run ID
```

Source watermark and ingestion watermark serve different purposes, although the runner uses the same UTC upper
bound for both in a batch. Overwrite and missing-target bootstrap read complete retained history; incremental
merge can restrict its input using ingestion time. Bronze cannot advance beyond the committed raw bound.

```mermaid
sequenceDiagram
  participant Job as Batch process
  participant Target as Stage target
  participant State as Checkpoint table
  Job->>Target: Write batch
  alt Target write fails
    Target-->>Job: Error, stop stage
    Note over Job,State: Checkpoint remains unchanged
  else Target write succeeds
    Target-->>Job: Commit succeeds
    Job->>State: Update checkpoint
    alt Checkpoint write fails
      State-->>Job: Error, retry from old cursor
      Note over Job,Target: Raw may append duplicates, bronze must converge
    else Checkpoint write succeeds
      State-->>Job: Progress durable
    end
  end
```

Target and checkpoint are separate Delta transactions. Recovery favors replay over skipping uncommitted data;
no exactly-once or all-layer atomicity is promised.

## Data & state

```mermaid
erDiagram
  CHECKPOINT {
    string pipeline_id PK
    string stage PK
    timestamp watermark
    string run_id
  }
  RAW_RECORD {
    any source_fields
    timestamp _ingested_at
    string _run_id
  }
```

The checkpoint has a logical composite key; Delta storage does not enforce a primary-key constraint.
Raw schema varies by source. Run IDs correlate operations, without foreign-key enforcement or a complete run ledger.

```mermaid
stateDiagram-v2
  [*] --> Ready
  Ready --> Writing: read from committed cursor
  Writing --> TargetCommitted: target succeeds
  Writing --> Retry: target fails
  TargetCommitted --> Ready: checkpoint succeeds
  TargetCommitted --> Retry: checkpoint fails
  Retry --> Writing: restart from durable cursor
```

These are conceptual execution states, not persisted status rows. Advancing a checkpoint before target commit is
an invalid transition; concurrent writers are outside this state model.

## Deployment

```mermaid
flowchart LR
  subgraph local["Developer host"]
    python["CLI and tests<br/>[Python/Java]<br/>local verification"]:::container
    dockerTests["Test container<br/>[Linux Docker]<br/>locked test runtime"]:::container
  end
  subgraph workspace["Databricks workspace"]
    job["Bundle job<br/>[Databricks]<br/>batch execution"]:::container
    policy["Cluster policy<br/>[Databricks]<br/>pinned DBR and Spark config"]:::container
    pools["Instance pools<br/>[Azure VMs]<br/>on-demand driver, spot workers"]:::container
    monitor["Monitor app<br/>[Databricks App]<br/>recent runs, run now"]:::container
    catalogs[("Catalogs and schemas<br/>[Unity Catalog]<br/>governed Delta data")]:::store
  end
  python -.->|"databricks bundle deploy"| job
  job -->|"job cluster under"| policy
  policy -->|"draws nodes from"| pools
  monitor -->|"views and triggers runs"| job
  job -->|"reads and writes named Delta tables"| catalogs
  classDef container fill:#1168bd,color:#fff,stroke:#0b4884
  classDef store fill:#1168bd,color:#fff,stroke:#0b4884
```

Local Spark checks do not reproduce Unity Catalog permissions or sharing. Bundle deployment requires configured
workspace identities, source access and provisioned catalogs; a checked-in bundle is not evidence of deployment.
Pools, the cluster policy and the monitor app are deployed only for the shared `development` and `release` targets.
`make test-docker` builds and runs the complete local suite inside the Linux container. Python, Java, test data,
and coverage files live in its filesystem; host runtime installations are not required.

## Invariants & boundaries

| Invariant | How to check |
| --- | --- |
| Raw adds technical metadata only and writes append | Inspect raw stage and raw transformation tests. |
| Source reads have explicit schemas; session timezone is UTC | Inspect readers, session factory and reader tests. |
| Checkpoints follow successful target writes | Inspect stage call order and failure-path tests. |
| Bounds are aware UTC, strictly increasing; bronze does not outrun raw | Inspect raw/bronze bound validation. |
| Bronze merge has at most one incoming row per business key | Inspect normalization/deduplication and behavior tests. |
| Merge and dedup use consistent version ordering | Inspect bronze expressions and catalog merge tests. |
| Bronze overwrite uses full retained history | Inspect overwrite branch and orchestration tests. |
| Gold can consume bronze or silver | Inspect publish configuration and runner dispatch tests. |
| Transformations do not read/write storage | Scan imports and Spark I/O calls in `src/transformations/`. |
| Catalog APIs and path APIs remain distinct | Inspect `saveAsTable`/`forName` versus `save`/`forPath` call sites. |
| One writer owns each pipeline and target set | Check job concurrency and operator job/identity inventory. |
| Central team alone publishes production silver | Check Unity Catalog grants and job identities. |
| Sharing exposes only approved outputs | Review operator share membership and recipient grants. |

## Cross-cutting

The deployment target is Databricks Runtime 18 LTS (Spark 4.1). Local engines and
Arrow dependencies belong to the optional `local-spark` group; bundle and notebook
authoring tools have separate optional groups. The deployed wheel requires only
application settings libraries and uses the runtime's Spark/Delta stack. Bundles
use the direct deployment engine and GitHub OIDC authentication. See the
[dependency audit and connector requirements](docs/dependencies.md).

Configuration uses Pydantic validation and explicit source schemas. Keep credentials out of checked-in JSON and
logs; resolve source credentials through the deployment's approved secret facilities. Unity Catalog grants, table
ownership and separate job identities are production governance controls, not inferred from table names.

Stage failures propagate; operators or jobs retry from the last durable cursor. A whole-run retry uses a fresh
upper bound because previously committed stages reject non-increasing bounds. The raw/bronze stage functions are
also callable independently for controlled recovery. Silver/gold have no independent checkpoint: full refresh
publication follows bronze in the runner. Raw uses source-time bounds; bronze uses ingestion metadata and
deterministic consolidation. Gold's input is selected by `gold_source`; silver is optional for bronze-fed gold.
Tests separate pure DataFrame behavior from mocked stage sequencing and I/O; actual Databricks execution is a
separate integration check. See the
[design limits](docs/architecture/medallion-design.md#increment-and-recovery-contract).

## Decisions

- [001 Delta Lake as default storage layer](docs/adr/001-delta-lake-as-storage-layer.md) — Accepted.
- [0002 Explicit batch medallion stages](docs/adr/0002-use-batch-medallion-stages.md) — Accepted.
- [0003 Bundle resources: YAML by default, Python when computed](docs/adr/0003-bundle-resources-yaml-vs-python.md) — Accepted.

## Risks & debt

- Source watermark completeness is a contract: late/backdated rows need reconciliation or a different ingestion adapter.
- Snapshot append and latest-row consolidation do not represent source deletions; CDC/tombstones are future work.
- Raw write/checkpoint failures replay data; concurrent jobs and clock rollback require operator intervention.
- Rebuilding from raw depends on retained history; define retention before deleting or vacuuming data.
- Schema evolution, quality quarantine and organization-specific SSOT definitions need project-specific design.
- Raw requests liquid clustering on `_ingested_at`; other layout tuning and predictive optimization are operator steps.
- Catalog grants and sharing require operator provisioning; the runner creates neither permissions nor recipients.
- Local tests do not establish Databricks runtime, Unity Catalog or external sharing correctness.
