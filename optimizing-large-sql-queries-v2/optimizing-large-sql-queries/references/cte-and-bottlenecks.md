# Engine-Specific CTE Behavior and Bottleneck Playbook

## CTE Materialization vs. Inlining Decision Matrix

1. **Count Downstream References First**:
   - **1 reference**: Keep as a CTE for readability in all modern engines (inlining enables predicate pushdown and column pruning). Exception: MySQL CTEs with `GROUP BY`, `DISTINCT`, `LIMIT`, `UNION`, aggregates, or window functions always materialize—push selective outer `WHERE` filters *inside* the CTE body manually.
   - **2+ references**:
     - **PostgreSQL 12+**: Materializes automatically on 2+ references (confirm `CTE Scan` in `EXPLAIN`). Use `WITH cte AS MATERIALIZED (...)` to guarantee single evaluation, or `AS NOT MATERIALIZED` when each caller applies a selective outer filter that benefits from base-table index seeks.
     - **BigQuery**: Non-recursive CTEs are **not** materialized. Referencing a CTE scanning 500 GB three times can bill ~1.5 TB. Refactor into a single-pass query (`CASE WHEN` / window functions) or a script-scoped `CREATE TEMP TABLE tmp_stage AS ...`.
     - **SQL Server**: CTEs are expanded inline rather than materialized; repeated references re-execute and hurt cardinality estimates. Materialize heavy shared CTEs into an indexed `#temp` table (`CREATE CLUSTERED INDEX` on the join key).
     - **Snowflake**: Generally inlined; check `TableScan` count in `GET_QUERY_OPERATOR_STATS`. If a multi-reference CTE scans hundreds of millions of rows repeatedly, persist to a `CREATE TEMPORARY TABLE` or collapse into a single pass.
     - **MySQL 8.0+**: If materialized, a CTE is built once and shared across references, but loses base-table indexes. Use `/*+ NO_MERGE(cte_name) */` or `/*+ MERGE(cte_name) */` only when no non-mergeable construct is present and verified by `EXPLAIN ANALYZE`.

## Top Execution-Plan Bottleneck Signatures and Fixes

- **Disk Spills (`temp read/written` in PG, `TempDB` in SQL Server, `bytes_spilled_to_remote_storage` in Snowflake, `shuffle_output_bytes_spilled` in BigQuery)**:
  - Check for **exploding joins** (`output_rows >> input_rows`) caused by non-unique join keys or missing join predicates.
  - Eliminate `SELECT *` early—engines spill full row widths, including unused wide JSON/TEXT columns.
  - Pre-aggregate large fact tables before joining to dimensions to shrink intermediate row counts substantially.
  - Push `LIMIT` / `QUALIFY` down where semantically valid; avoid unnecessary `ORDER BY` inside CTEs.
- **Repeated Nested Loop Index Probes (`loops=10000`, high `Index Searches` in PG 18, Key Lookups in SQL Server)**:
  - Decorrelate correlated subqueries in `SELECT` / `WHERE` into `JOIN`s, `EXISTS` semi-joins, or window functions.
  - Add covering `INCLUDE (...)` columns on nonclustered/B-tree indexes to eliminate heap or clustered key lookups.
- **Defeated Index or Partition Pruning (`Seq Scan`, `partitions_scanned == partitions_total`)**:
  - Replace non-SARGable filters like `WHERE DATE(created_at) = '2026-01-15'` with half-open ranges: `WHERE created_at >= '2026-01-15' AND created_at < '2026-01-16'`.
  - Eliminate implicit type casts (e.g., comparing an `INT` column to a `'123'` string literal) and `COALESCE(col, '') != 'x'` on indexed columns.
  - In BigQuery, apply partition bounds directly on the fact table rather than relying on filtering through an unfiltered dimension join.
- **Recursive CTE Runaways**:
  - Always enforce an explicit `depth < N` guard, select minimal columns inside the recursive member, index the join key (`parent_id`), and add cycle detection.
