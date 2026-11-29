# Architecture Decision Records

This folder contains Architecture Decision Records (ADRs) for this project. An ADR documents a significant architectural choice, the context that motivated it, the decision made, and the consequences — including trade-offs accepted.

## Format

Each ADR is a Markdown file named `NNNN-short-title.md` with a zero-padded sequence number (e.g. `0004-use-delta-sharing.md`). The first record uses three digits (`001`); use four digits for new records. Use the template below.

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
| [0002](0002-use-batch-medallion-stages.md) | Explicit batch medallion stages | Accepted | 2026-11-15 |
| [0003](0003-bundle-resources-yaml-vs-python.md) | Bundle resources: YAML by default, Python when computed | Accepted | 2026-11-29 |
