# Architecture Decision Records

This folder contains Architecture Decision Records (ADRs) for this project. An ADR documents a significant architectural choice, the context that motivated it, the decision made, and the consequences — including trade-offs accepted.

## Format

Each ADR is a Markdown file named `NNN-short-title.md` (e.g. `001-use-delta-lake.md`). Use the template below.

```markdown
# ADR-NNN: Title

**Date**: YYYY-MM-DD
**Status**: Proposed | Accepted | Deprecated | Superseded by ADR-NNN

## Context

Why is this decision needed? What forces or constraints are at play?

## Decision

What was decided?

## Consequences

What becomes easier or harder as a result of this decision?
What trade-offs are accepted?
```

## Status Lifecycle

| Status | Meaning |
|--------|---------|
| Proposed | Under discussion, not yet adopted |
| Accepted | In effect |
| Deprecated | No longer relevant but kept for history |
| Superseded | Replaced by a newer ADR (link it) |

---

## Index

| # | Title | Status | Date |
|---|-------|--------|------|
| [001](001-delta-lake-as-storage-layer.md) | Delta Lake as default storage layer | Accepted | 2026-03-29 |
| [0002](0002-use-batch-medallion-stages.md) | Explicit batch medallion stages | Proposed | 2026-11-15 |
