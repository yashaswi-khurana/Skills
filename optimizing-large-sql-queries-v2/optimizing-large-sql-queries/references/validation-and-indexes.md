# Result Equivalence Validation and Safe Index Rollout

Never validate an optimization with `COUNT(*)` and `SUM()` alone—canceling errors, shifted `NULL`s, or duplicated rows frequently pass aggregate sanity checks.

## Dialect-Specific Result Equivalence Templates

Always run old (`q_old`) and new (`q_new`) against the exact same staging snapshot. Always list columns explicitly (never `SELECT *`).

### 1. PostgreSQL & MySQL 8.0.31+ (Native Multiset Diff with `EXCEPT ALL`)
`EXCEPT ALL` preserves duplicate multiplicity (`max(m - n, 0)`) and treats two `NULL`s as equal:
```sql
WITH q_old AS ( /* old query */ ),
     q_new AS ( /* new query */ )
(SELECT 'ONLY_IN_OLD' AS src, col1, col2, col3 FROM q_old
 EXCEPT ALL
 SELECT 'ONLY_IN_OLD' AS src, col1, col2, col3 FROM q_new)
UNION ALL
(SELECT 'ONLY_IN_NEW' AS src, col1, col2, col3 FROM q_new
 EXCEPT ALL
 SELECT 'ONLY_IN_NEW' AS src, col1, col2, col3 FROM q_old)
LIMIT 100;
-- Target: 0 rows returned.
```

### 2. SQL Server (`EXCEPT` Lacks `ALL` — Tag Duplicates with `ROW_NUMBER()`)
```sql
WITH q_old AS (
  SELECT col1, col2, col3,
         ROW_NUMBER() OVER (PARTITION BY col1, col2, col3 ORDER BY (SELECT NULL)) AS rn
  FROM ( /* old query */ ) o
),
q_new AS (
  SELECT col1, col2, col3,
         ROW_NUMBER() OVER (PARTITION BY col1, col2, col3 ORDER BY (SELECT NULL)) AS rn
  FROM ( /* new query */ ) n
)
SELECT 'ONLY_IN_OLD' AS src, col1, col2, col3, rn FROM q_old
EXCEPT
SELECT 'ONLY_IN_OLD' AS src, col1, col2, col3, rn FROM q_new
UNION ALL
SELECT 'ONLY_IN_NEW' AS src, col1, col2, col3, rn FROM q_new
EXCEPT
SELECT 'ONLY_IN_NEW' AS src, col1, col2, col3, rn FROM q_old;
-- Target: 0 rows returned.
```

### 3. Snowflake (Fast `HASH_AGG` Fingerprint + `MINUS` Drill-Down)
*Critical: Never use `HASH_AGG(*)`; column reordering alters the hash. Always specify explicit column names.*
```sql
WITH old_h AS (SELECT COUNT(*) AS cnt, HASH_AGG(col1, col2, col3) AS h FROM ( /* old */ )),
     new_h AS (SELECT COUNT(*) AS cnt, HASH_AGG(col1, col2, col3) AS h FROM ( /* new */ ))
SELECT old_h.cnt AS old_cnt, new_h.cnt AS new_cnt,
       old_h.h = new_h.h AS exact_multiset_match
FROM old_h CROSS JOIN new_h;
```
If `exact_multiset_match = FALSE`, isolate differing rows with `MINUS` or `HASH(col1, col2, col3) NOT IN (...)`.

### 4. BigQuery (Duplicate-Aware `EXCEPT DISTINCT` + Row-JSON Fingerprint)
BigQuery supports `EXCEPT DISTINCT` (not `EXCEPT ALL`). Tag duplicates with `ROW_NUMBER()` over `TO_JSON_STRING(STRUCT(...))` before diffing, or compare grouped `FARM_FINGERPRINT(STRING_AGG(TO_JSON_STRING(t)))`:
```sql
WITH q_old AS (
  SELECT col1, col2, col3,
         ROW_NUMBER() OVER (PARTITION BY TO_JSON_STRING(STRUCT(col1, col2, col3))) AS rn
  FROM ( /* old query */ )
),
q_new AS (
  SELECT col1, col2, col3,
         ROW_NUMBER() OVER (PARTITION BY TO_JSON_STRING(STRUCT(col1, col2, col3))) AS rn
  FROM ( /* new query */ )
)
(SELECT 'ONLY_IN_OLD' AS src, * FROM q_old EXCEPT DISTINCT SELECT 'ONLY_IN_OLD' AS src, * FROM q_new)
UNION ALL
(SELECT 'ONLY_IN_NEW' AS src, * FROM q_new EXCEPT DISTINCT SELECT 'ONLY_IN_NEW' AS src, * FROM q_old)
LIMIT 100;
```

## Safe Index & Storage Rollout Protocols

- **PostgreSQL**:
  - Test candidate indexes with zero disk/build cost in staging using `HypoPG`:
    ```sql
    SELECT * FROM hypopg_create_index('CREATE INDEX ON orders (customer_id, status, created_at DESC)');
    EXPLAIN SELECT ...; -- Must run EXPLAIN without ANALYZE!
    SELECT hypopg_reset();
    ```
  - Check write amplification: indexing frequently updated columns disables PostgreSQL **HOT (Heap-Only Tuple)** updates and increases page writes and WAL volume.
  - Audit unused or redundant indexes via `pg_stat_user_indexes` (`idx_scan = 0`).
  - Build validated indexes online with `CREATE INDEX CONCURRENTLY`, then confirm `indisvalid = true` in `pg_index`.
- **MySQL 8.0+ / 8.4**:
  - Stage new indexes invisibly (`CREATE INDEX idx_name ON tbl (cols) INVISIBLE;`), verify plan in one session with `SET SESSION optimizer_switch = 'use_invisible_indexes=on';`, then flip to `VISIBLE`.
  - Before dropping suspected unused indexes (`sys.schema_unused_indexes` / `sys.schema_redundant_indexes`), mark `INVISIBLE` across a full business cycle first (note: invisible indexes still incur write overhead until dropped, and primary keys cannot be made invisible).
- **SQL Server**:
  - Order composite index keys as: Equality predicates -> Range predicates (`>`, `<`, `BETWEEN`) -> `ORDER BY` columns; place `SELECT`-only columns in `INCLUDE (...)`.
  - Audit unused indexes via `sys.dm_db_index_usage_stats` only after `>= 14` days of server uptime (`sys.dm_os_sys_info.sqlserver_start_time`), and check for FK-supporting indexes or optimizer statistics before dropping.
- **Snowflake & BigQuery**:
  - Standard Snowflake tables and BigQuery tables do not use B-tree indexes. Recommend clustering keys in Snowflake primarily on multi-TB tables with high overlap depth (`SYSTEM$CLUSTERING_INFORMATION`), prioritizing columns most actively used in selective filters followed by join predicates, and estimate credit cost first with `SYSTEM$ESTIMATE_AUTOMATIC_CLUSTERING_COSTS`.
  - In BigQuery, partition by date/timestamp, ingestion time, or integer range and cluster on up to 4 frequently filtered or joined columns (most commonly filtered column first; avoid near-unique leading columns like UUIDs).
