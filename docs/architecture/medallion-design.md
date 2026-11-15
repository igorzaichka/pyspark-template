# Medallion pipeline design

Status: Proposed; the repository implements an initial batch skeleton of this design.

## Starting point

The original template supplied a Spark session factory, a CSV reader, path-based Delta writers and an example
transformation. Its application entry point started Spark without orchestrating the layers.

```mermaid
flowchart LR
  notebook["Example notebook<br/>[Python]<br/>runs sample ETL"]:::container
  files["Input files<br/>[CSV]<br/>source records"]:::external
  delta[("Output path<br/>[Delta]<br/>sample output")]:::store
  notebook -->|"reads CSV with schema"| files
  notebook -->|"writes Delta"| delta
  classDef container fill:#1168bd,color:#fff,stroke:#0b4884
  classDef store fill:#1168bd,color:#fff,stroke:#0b4884
  classDef external fill:#999,color:#fff,stroke:#6b6b6b
```

This baseline had reusable I/O but no catalog ownership, raw history or durable processing cursor.

## Proposed data and ownership boundaries

```mermaid
flowchart LR
  sources["Sources<br/>[files/JDBC]<br/>business records"]:::external
  raw[("Raw catalog<br/>[Delta]<br/>append history")]:::store
  bronze[("Bronze catalog<br/>[Delta]<br/>latest source records")]:::store
  silver[("Silver catalog<br/>[Delta]<br/>company SSOT")]:::store
  gold[("Gold catalog<br/>[Delta]<br/>product marts")]:::store
  share["Authorized shares<br/>[Delta Sharing]<br/>external publication"]:::external
  recipient["Recipients<br/>[external systems]<br/>consume products"]:::external
  sources -.->|"planned: append payload and metadata"| raw
  raw -.->|"planned: normalize, dedup, merge/overwrite"| bronze
  bronze -.->|"planned: central team transforms"| silver
  bronze -.->|"planned: product transforms"| gold
  silver -.->|"planned: product transforms"| gold
  gold -.->|"planned: operator authorizes outputs"| share
  share -.->|"planned: grants read access"| recipient
  classDef store fill:#1168bd,color:#fff,stroke:#0b4884
  classDef external fill:#999,color:#fff,stroke:#6b6b6b
```

Dashed edges describe the target design, including operator provisioning. Gold explicitly accepts bronze or silver;
the organization does not force every product through an SSOT object. Authorized outputs from other layers can
also be shared after explicit governance approval; the diagram shows the usual gold publication boundary.

| Layer | Owner | Contract |
| --- | --- | --- |
| Raw | Ingestion/platform team | Append source records unchanged except `_ingested_at` and `_run_id` metadata. |
| Bronze | Source/domain data team | Normalize names, reject collisions, consolidate one latest row per business key. |
| Silver | Specialized central team | Own definitions, joins and quality contracts for company standard objects. |
| Gold | Product team | Publish product-specific marts from approved bronze or silver inputs. |
| Technical state | Platform team | Persist stage progress only after that stage's target write succeeds. |

Unity Catalog grants and separate service principals enforce these ownership boundaries. A Python module cannot
enforce team identity. The example can run end to end under a development identity; production separates the jobs
and grants. Catalogs, schemas, grants and sharing recipients are operator-managed prerequisites. Raw writes request
liquid clustering on `_ingested_at`; operators tune other layouts and enable production predictive optimization.

## Increment and recovery contract

Raw incremental reads use the source update timestamp in `(previous watermark, run upper bound]`. Every run uses
one timezone-aware UTC upper bound. `_ingested_at` is a literal batch timestamp, distinct from the source timestamp;
it supports downstream progress and physical clustering without altering business fields. Snapshot mode reads the
full source when no reliable source watermark exists.

The source contract requires non-null timestamps, reliable update timestamps and complete visibility through the
chosen upper bound. A row arriving later with an older timestamp is not discoverable by this cursor. Sources that
cannot meet the contract need an explicit delayed bound, overlap and reconciliation policy, or CDC/log offsets.
The skeleton does not implement CDC, delete propagation, an overlap window or automatic reconciliation.

Each stage commits its Delta target before committing its checkpoint. These are separate transactions. Failure
after the raw append but before checkpoint commit causes raw replay on retry: ingestion is at least once. Bronze
must converge under replay using deterministic ordering and merge conditions. Neither Delta ACID on one table nor
a timestamp cursor creates a transaction across all layers.

Bronze merge consumes an ingestion-time increment and picks the latest source version by configured `sequence_by`
columns, ingestion timestamp and a deterministic row hash. When configured, the source watermark must lead
`sequence_by`. The target comparison uses the same ordering. Bronze
overwrite rebuilds from complete raw history through its bound; overwriting with only an increment would erase
unrelated business keys. Append history does not encode source deletions, even when ingestion uses snapshots.

Only one writer may operate a pipeline and its targets at a time. Job concurrency of one helps for that job but
does not fence another job, manual CLI execution or another pipeline targeting the same table. Clock rollback and
manual cursor edits require operator recovery. Do not advance or reset checkpoints independently of retained data.

Silver and gold examples rebuild and overwrite their outputs. They demonstrate extension points, not a universal
business model. The runner always starts at raw; retry it with a fresh upper bound so already committed stages can
advance. Raw/bronze functions also support operator-directed stage recovery. Silver/gold have no checkpoint, and
their transforms can be republished from durable upstream tables. Publishing multiple tables does not create a
consistent cross-table snapshot.

## Options and recommendation

| Option | Benefits | Costs / decision |
| --- | --- | --- |
| Batch stages and Delta checkpoints | Inspectable skeleton. | Recommended; requires source and writer contracts. |
| Streaming / Auto Loader / managed pipelines | Managed ingestion offsets. | Defer until scale or latency requires it. |
| Mandatory silver before gold | Uniform path. | Reject: products need direct bronze access. |
| CDC and transaction-log offsets | Represents deletes; avoids source clocks. | Future source-specific adapter. |

Use Spark's built-in readers for the supported initial formats. Custom Python DataSource implementations are a
future extension when a system lacks a suitable reader. See
[Databricks data sources](https://docs.databricks.com/aws/en/pyspark/datasources).
Deduplicate before merge because ambiguous multiple source matches can fail; see
[Databricks MERGE](https://docs.databricks.com/aws/en/delta/merge).
Provision recipients and shares separately; see [Databricks sharing](https://docs.databricks.com/aws/en/delta-sharing/).

## Impact on invariants

- Raw alone is append-only; the existing general recommendation to merge applies to consolidated datasets.
- All catalog writes use table APIs and three-part names; existing path APIs retain their filesystem semantics.
- Pure transformations receive DataFrames and do not access Spark tables, checkpoints or credentials.
- Explicit schemas, UTC, built-in expressions and Delta remain mandatory.
- Accepted [ADR-001](../adr/001-delta-lake-as-storage-layer.md) remains unchanged; its general idempotency language
  does not promise exactly-once raw ingestion or multi-table atomicity.

Implementation location and present limitations are tracked in [ARCHITECTURE.md](../../ARCHITECTURE.md).
