---
name: optimizing-large-sql-queries
description: >-
  Optimize massive SQL queries using DDL schemas, execution plans, CTE
  chunking, PII redaction, and equivalence checks. Use for slow SQL, EXPLAIN
  ANALYZE, disk spills, or multi-CTE tuning.
license: MIT
compatibility: >-
  Requires Python 3.10+ for bundled sanitization and CTE chunking scripts.
  Database access is optional and must be strictly read-only.
metadata:
  author: data-platform-engineering
  version: "1.0.0"
  dialects: "postgresql,mysql,sqlserver,snowflake,bigquery"
allowed-tools: Read Grep Glob Bash(python3 scripts/*)
---

# Optimizing Large SQL Queries

Follow this five-step procedure whenever asked to tune, speed up, lower compute cost for, or refactor a large or slow SQL query. Never rewrite a query in a vacuum without schema, scale, and execution-plan context.

## Non-Negotiable Guardrails

1. **Read-Only Discipline**: Never execute `INSERT`, `UPDATE`, `DELETE`, `MERGE`, `CREATE`, `ALTER`, `DROP`, or `TRUNCATE` statements. If the user asks to analyze a DML statement's plan in PostgreSQL, instruct them to run `BEGIN; EXPLAIN (ANALYZE, BUFFERS) ...; ROLLBACK;` on staging only.
2. **Sanitize Before Sharing**: Before pasting user-supplied SQL or execution plans into external prompts, reports, or tickets, run `scripts/sanitize_sql_and_plan.py` to redact PII, secrets, comments, and literal values while preserving execution telemetry.
3. **Never Guess Missing Context**: If the SQL dialect, table DDL/indexes, approximate row counts, or execution plan are missing, ask for them explicitly using the exact commands in `references/dialect-diagnostics.md` before proposing index changes or major rewrites.
4. **Preserve Exact Semantics**: Every optimization must preserve output columns, row counts, duplicate multiplicity, and `NULL` handling. Never substitute `UNION ALL` for `UNION` or `NOT EXISTS` for `NOT IN` without explicitly flagging the duplicate or `NULL` behavior difference.

## Workflow

### Step 1: Sanitize and Inspect Query Structure

If the SQL query is provided as a file or exceeds 80 lines (or contains multiple CTEs), run the bundled analysis scripts first:

```bash
python3 scripts/sanitize_sql_and_plan.py --mode sql --input query.sql --output query.sanitized.sql
python3 scripts/analyze_and_chunk_sql.py --input query.sanitized.sql --format json
```

Inspect the JSON report for:
- `read_only_check.is_read_only`: If `false`, halt execution recommendations and switch to safe staging-only analysis.
- `ctes[].downstream_ref_count`: Flag any CTE referenced `>= 2` times (high re-evaluation risk in BigQuery, Snowflake, and SQL Server).
- `ctes[].flags`: Note static anti-patterns (`SELECT_STAR`, `NON_SARGABLE_PREDICATE`, `LEADING_WILDCARD_LIKE`, `NOT_IN_SUBQUERY`, `UNION_DISTINCT`, `RECURSIVE_NO_DEPTH_GUARD`).

### Step 2: Gather Missing Database Context

Verify you have all four context pillars before diagnosing bottlenecks:
1. **SQL Dialect and Version** (e.g., PostgreSQL 18, MySQL 8.4, SQL Server, Snowflake, BigQuery).
2. **Table DDL, Keys, Indexes, Partitioning/Clustering** for every table listed in `base_tables`.
3. **Approximate Row Counts and Table Sizes** (from catalog metadata—never recommend `SELECT COUNT(*)` on massive tables).
4. **Actual Execution Plan / Profile** (sanitized via `scripts/sanitize_sql_and_plan.py --mode plan`).

If any pillar is missing, read `references/dialect-diagnostics.md` and give the user the exact, copy-paste-ready metadata commands for their dialect (including read-only session and timeout wrappers). Stop and wait for the output unless the user explicitly asks for a preliminary static-only review—in which case label every recommendation as an **unverified static hypothesis**.

### Step 3: Isolate the Bottleneck and Chunk Massive Queries

Do not rewrite a 300+ line multi-CTE query in a single pass. Read `references/cte-and-bottlenecks.md` and execute this decomposition protocol:

1. **Rank Plan Hotspots**: Identify the top 1–3 operators consuming the majority of execution time, buffer/disk reads, bytes scanned, or local/remote disk spills.
2. **Trace to CTE or Join Block**: Map the hottest plan node back to the specific CTE, subquery, or join in the `analyze_and_chunk_sql.py` output.
3. **Chunk by Dependency Boundary**: Optimize 1–2 CTEs at a time alongside only the DDL and row counts for the base tables those CTEs touch. Verify logical equivalence of the chunk before moving downstream.
4. **Apply Dialect-Aware CTE Strategy**:
   - **PostgreSQL 12+**: Single-reference, side-effect-free CTEs inline automatically; add `MATERIALIZED` only when forcing single evaluation of a shared CTE, or `NOT MATERIALIZED` when an unwanted optimization fence blocks predicate pushdown.
   - **BigQuery / SQL Server / Snowflake**: Non-recursive CTEs are not guaranteed to materialize; eliminate repeated references via single-pass conditional aggregation/windowing or deliberate temporary tables (`CREATE TEMP TABLE` / `#temp`).
   - **MySQL 8.0+**: Check `EXPLAIN FORMAT=TREE` for `Materialize CTE`; push selective outer filters inside materialized CTEs or test `/*+ MERGE() */` / `/*+ NO_MERGE() */` hints.

### Step 4: Produce the Evidence-Based Rewrite and Index Proposal

Read `assets/report-template.md` and populate every section strictly:
1. **Bottleneck Diagnosis**: Quote the exact lines/metrics from the execution plan (e.g., `Rows Removed by Filter`, `Buffers: shared read / temp written`, `Index Searches`, `bytes_spilled_to_remote_storage`, `shuffle_output_bytes_spilled`).
2. **Optimized SQL**: Apply targeted rewrites—predicate pushdown, SARGable date/range predicates, explicit column projection, pre-aggregation before fan-out joins, correlated subquery decorrelation, and window functions replacing self-joins.
3. **Index / Clustering Recommendations (With Trade-Offs)**: Propose only minimal, composite, or covering indexes (`INCLUDE`) justified by the plan. Explicitly warn about write amplification (e.g., PostgreSQL HOT updates, `INSERT`/`UPDATE` latency, clustering credit costs) and check for redundancy against existing indexes.
4. **Change-by-Change Explanation**: Map every SQL edit to the specific bottleneck it fixes and note any edge-case semantics (`NULL`s, duplicates, ties in `LIMIT` or `ROW_NUMBER`).

### Step 5: Generate Equivalence and Rollout Verification Scripts

Read `references/validation-and-indexes.md` and always deliver:
1. **Result-Set Equivalence Query**: Provide a dialect-appropriate validation query comparing old vs. new outputs on staging that verifies **both** row values and duplicate multiplicity (using `EXCEPT ALL` in PostgreSQL/MySQL 8.0.31+, `ROW_NUMBER()` + `EXCEPT` in SQL Server, explicit-column `HASH_AGG` + `MINUS` in Snowflake, or `ROW_NUMBER()` + `EXCEPT DISTINCT` in BigQuery).
2. **Before/After Plan Benchmark Checklist**: Compare logical I/O, buffers/bytes processed, spills, and cold/warm runtimes (reminder: disable result caching in Snowflake/BigQuery during benchmarking).
3. **Safe Index Testing Plan**: Recommend `HypoPG` (`hypopg_create_index`) + `CREATE INDEX CONCURRENTLY` for PostgreSQL, `INVISIBLE` index staging for MySQL 8.0+, `sys.dm_db_index_usage_stats` review for SQL Server, or `bq query --dry_run` + `JOBS_BY_PROJECT` verification for BigQuery.
