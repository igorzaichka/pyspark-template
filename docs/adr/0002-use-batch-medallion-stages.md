# 0002 Use explicit batch medallion stages with replayable raw history

Status: Accepted

Date: 2026-11-15

## Context

The template needs an initial Databricks pipeline skeleton with immutable ingestion history, source consolidation,
centrally governed company objects and independently owned product marts. Products may consume bronze directly.
The existing Delta utilities do not define layer ownership, incremental progress or failure recovery.

## Decision

Use Unity Catalog Delta tables in raw, bronze, silver and gold catalogs. Raw appends business payloads with only
ingestion timestamp and run identifier metadata. Bronze normalizes names and deterministically selects the latest
record per business key; it merges increments or overwrites from full retained raw history. A specialized team owns
silver SSOT definitions. Product teams publish gold from bronze or silver. Operators provision authorized Delta
Sharing outputs, recipients and grants separately from pipeline execution.

Persist per-pipeline, per-stage timestamps in a technical Delta table after successful target writes. Require one
writer for each pipeline and target set. Source timestamp cursors use exclusive lower and inclusive upper bounds;
snapshot reads support sources without a suitable watermark. Treat raw ingestion as at least once because its
append and checkpoint are separate commits. Use the same total ordering for bronze deduplication and conditional
merge so replay does not replace a newer business version with an older one.

Keep transforms independent of I/O and use thin orchestration over reusable readers and catalog writers. Retain
the existing path writers as distinct APIs. Ship example silver/gold transforms and operator SQL rather than a
framework for arbitrary business logic, automatic access provisioning or streaming ingestion.

## Alternatives

- Mandatory silver for every mart gives one path but prevents the explicitly required direct bronze consumption.
- Auto Loader, Structured Streaming or managed pipelines can manage source progress at higher scale but expand
  the initial template's execution model and operational prerequisites.
- Source CDC offsets handle deletes and late data more reliably but need source-specific connectors and contracts.
- Advancing the checkpoint before writing data risks permanent data loss after a failed write and is rejected.

## Consequences

The skeleton exposes stage ownership and replay behavior with few abstractions and no new orchestration service.
Single-table Delta commits remain atomic, but a run is not atomic across tables. Raw can contain retry duplicates;
bronze convergence is a prerequisite for downstream replay. Timestamp-based ingestion can miss late/backdated
changes, and snapshot appends do not represent deletions. Full-history overwrite costs grow with retained history.
Production users must define retention, source completeness, schema evolution, CDC/deletes, monitoring and access
controls. A job concurrency setting does not prevent competing jobs or manual writers.

This decision builds on accepted [ADR-001](001-delta-lake-as-storage-layer.md) without changing its storage choice.
See [the design proposal](../architecture/medallion-design.md) for ownership and recovery details.
