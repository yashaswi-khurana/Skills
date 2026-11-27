# SQL Optimization Report Template

## 1. Environment & Bottleneck Diagnosis
- **Dialect / Version**: `[e.g., PostgreSQL 18 / BigQuery / Snowflake]`
- **Scope**: `[Full query | Chunk: CTE <name> (Lines X–Y)]`
- **Primary Bottlenecks (from Execution Plan)**:
  1. `[Operator / Node]` — `[Exact metric: e.g., Buffers shared read=4850, temp written=305 | 94% of runtime]`
  2. `[Operator / Node]` — `[Exact metric: e.g., Multi-referenced CTE scanned 3x -> 1.5 TB billed]`

## 2. Optimized SQL
```sql
-- Paste production-ready rewritten SQL here
```

## 3. Change-by-Change Rationale & Semantic Guarantees
| Change | Bottleneck Addressed | Semantic Safety Check (`NULL`s / Duplicates / Ties) |
| :--- | :--- | :--- |
| `[e.g., Replaced DATE(created_at) = ... with half-open range]` | `[Restores B-tree / partition pruning]` | `[Exact timestamp boundary match verified]` |

## 4. Index, Partitioning, or Clustering Proposals (With Trade-Offs)
| Proposal DDL | Target Plan Node | Write / Maintenance Trade-Off | Safe Test Command |
| :--- | :--- | :--- | :--- |
| `[CREATE INDEX ...]` | `[Eliminates Sort + Key Lookup]` | `[Check HOT update impact / storage size]` | `[hypopg_create_index / INVISIBLE / dry_run]` |

## 5. Staging Validation & Benchmark Checklist
1. **Equivalence Diff Query** (Target: `0` differing rows / exact hash match):
```sql
-- Dialect-specific equivalence script from references/validation-and-indexes.md
```
2. **Performance Telemetry Comparison**:
| Metric | Baseline (Before) | Optimized (After) | Delta |
| :--- | :--- | :--- | :--- |
| Execution Time (Cold / Warm) | | | |
| Logical I/O / Buffers / Bytes Scanned | | | |
| Disk / Remote / Shuffle Spill | | | |

---

## Standalone Structured Prompt (For Manual Chat UI Chunking)

> **Role**: Act as a Senior Database Administrator specializing in `[SQL Dialect & Version]`.
> **Goal**: Optimize the sanitized SQL chunk below to reduce execution time, I/O, and memory/disk spills without altering output rows, duplicates, or `NULL` behavior.
> **Context**:
> - Table Schemas, Keys & Indexes: `[Paste DDL]`
> - Approximate Row Counts & Sizes: `[Paste catalog estimates]`
> - Sanitized Execution Plan: `[Paste sanitized EXPLAIN ANALYZE / profile]`
> - CTE Reference Count & Upstream Graph: `[Paste analyze_and_chunk_sql.py JSON summary]`
> **SQL Chunk**:
> ```sql
> [Paste sanitized SQL chunk]
> ```
> **Instructions**: Populate Sections 1–5 of the SQL Optimization Report Template above. Flag any missing context before recommending schema or index changes.
