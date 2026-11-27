# Dialect Context and Execution Plan Extraction

Always ask the user to run metadata queries inside a read-only session with a query timeout where supported. Never recommend `SELECT COUNT(*)` on large production tables to estimate table scale.

## PostgreSQL (16–18)

- **Session Safety**:
  ```sql
  SET default_transaction_read_only = on;
  SET statement_timeout = '60s';
  ```
- **DDL & Indexes**:
  ```bash
  pg_dump --schema-only -t schema_name.table_name dbname
  ```
  Or via SQL for indexes:
  ```sql
  SELECT indexname, indexdef FROM pg_indexes WHERE schemaname = 'public' AND tablename = 'orders';
  ```
- **Approximate Row Counts & Table Size** (note: `reltuples = -1` if never vacuumed/analyzed):
  ```sql
  SELECT n.nspname AS schema_name, c.relname AS table_name,
         c.reltuples::bigint AS est_rows,
         pg_size_pretty(pg_total_relation_size(c.oid)) AS total_size
  FROM pg_class c
  JOIN pg_namespace n ON n.oid = c.relnamespace
  WHERE c.relkind IN ('r', 'p') AND c.relname IN ('orders', 'users');
  ```
- **Execution Plan** (PG 18 includes `BUFFERS` automatically with `ANALYZE`, plus `Index Searches`; pass `BUFFERS` explicitly on PG 16–17):
  ```sql
  EXPLAIN (ANALYZE, BUFFERS, VERBOSE, SETTINGS) SELECT ...;
  ```
  For DML statements on staging only:
  ```sql
  BEGIN;
  EXPLAIN (ANALYZE, BUFFERS) UPDATE ...;
  ROLLBACK;
  ```

## MySQL (8.0.31+ / 8.4)

- **Session Safety** (use a least-privilege `SELECT, SHOW VIEW` account in addition to session read-only mode):
  ```sql
  SET SESSION TRANSACTION READ ONLY;
  ```
- **DDL & Indexes**:
  ```sql
  SHOW CREATE TABLE db_name.table_name\G
  ```
- **Approximate Row Counts** (InnoDB `TABLE_ROWS` is an estimate):
  ```sql
  SELECT table_name, table_rows
  FROM information_schema.tables
  WHERE table_schema = 'db_name' AND table_name IN ('orders', 'users');
  ```
- **Execution Plan**:
  ```sql
  EXPLAIN ANALYZE SELECT ...;
  -- Or machine-readable JSON v2 (MySQL 8.3+/8.4+):
  SET explain_json_format_version = 2;
  EXPLAIN ANALYZE FORMAT = JSON SELECT ...;
  ```

## SQL Server (T-SQL)

- **DDL & Index Definitions** (captures key columns, `INCLUDE` columns, and filtered predicates):
  ```sql
  SELECT OBJECT_SCHEMA_NAME(i.object_id) AS schema_name,
         OBJECT_NAME(i.object_id) AS table_name,
         i.name AS index_name, i.type_desc, i.filter_definition,
         STRING_AGG(CASE WHEN ic.is_included_column = 0 THEN c.name END, ', ')
           WITHIN GROUP (ORDER BY ic.key_ordinal) AS key_cols,
         STRING_AGG(CASE WHEN ic.is_included_column = 1 THEN c.name END, ', ')
           WITHIN GROUP (ORDER BY ic.index_column_id) AS include_cols
  FROM sys.indexes i
  JOIN sys.index_columns ic ON i.object_id = ic.object_id AND i.index_id = ic.index_id
  JOIN sys.columns c ON ic.object_id = c.object_id AND ic.column_id = c.column_id
  WHERE i.object_id IN (OBJECT_ID('dbo.Orders'), OBJECT_ID('dbo.Users'))
  GROUP BY i.object_id, i.name, i.type_desc, i.filter_definition;
  ```
- **Approximate Row Counts** (`index_id IN (0, 1)` counts heap or clustered storage only, avoiding index double-counting):
  ```sql
  SELECT SCHEMA_NAME(t.schema_id) AS schema_name, t.name AS table_name,
         SUM(p.rows) AS est_rows
  FROM sys.tables t
  JOIN sys.partitions p ON t.object_id = p.object_id
  WHERE p.index_id IN (0, 1) AND t.name IN ('Orders', 'Users')
  GROUP BY t.schema_id, t.name;
  ```
- **Execution Plan & I/O Stats**:
  ```sql
  SET STATISTICS IO ON;
  SET STATISTICS TIME ON;
  SET STATISTICS XML ON;
  -- Run SELECT query here
  ```

## Snowflake

- **DDL**:
  ```sql
  SELECT GET_DDL('TABLE', 'DB_NAME.SCHEMA_NAME.TABLE_NAME');
  ```
- **Real-Time Row Counts, Size, and Clustering Keys** (prefer `INFORMATION_SCHEMA.TABLES` over `TABLE_STORAGE_METRICS`, which carries ~1-hour snapshot latency):
  ```sql
  SELECT table_schema, table_name, row_count, bytes, clustering_key, auto_clustering_on
  FROM DB_NAME.INFORMATION_SCHEMA.TABLES
  WHERE table_schema = 'SCHEMA_NAME' AND table_name IN ('ORDERS', 'USERS');

  SELECT SYSTEM$CLUSTERING_INFORMATION('DB_NAME.SCHEMA_NAME.ORDERS');
  ```
- **Pre-Execution Plan & Post-Execution Operator Profile** (turn off result caching when benchmarking; `GET_QUERY_OPERATOR_STATS` covers completed queries from the past 14 days):
  ```sql
  ALTER SESSION SET USE_CACHED_RESULT = FALSE;
  EXPLAIN USING TABULAR SELECT ...;
  -- After query completion:
  SELECT operator_id, parent_operators, operator_type,
         operator_statistics, execution_time_breakdown, operator_attributes
  FROM TABLE(GET_QUERY_OPERATOR_STATS(LAST_QUERY_ID()))
  ORDER BY operator_id;
  ```
- **Spillage & Pruning Check** (note: `ACCOUNT_USAGE.QUERY_HISTORY` has up to 45-minute latency):
  ```sql
  SELECT query_id, total_elapsed_time/1000 AS sec, partitions_scanned, partitions_total,
         bytes_spilled_to_local_storage, bytes_spilled_to_remote_storage
  FROM SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY
  WHERE query_id = '<QUERY_ID>';
  ```

## BigQuery (GoogleSQL)

*Reminder: Always qualify `INFORMATION_SCHEMA` with a dataset or exact `region-<LOCATION>` prefix, and write `INFORMATION_SCHEMA` and view names in UPPERCASE. Every on-demand `INFORMATION_SCHEMA` query bills at least 10 MB and is never cached.*

- **DDL**:
  ```sql
  SELECT table_name, table_type, ddl
  FROM `project_id.dataset_id.INFORMATION_SCHEMA.TABLES`
  WHERE table_name IN ('orders', 'users');
  ```
- **Approximate Row Counts, Partitions, and Logical Bytes**:
  ```sql
  SELECT table_schema, table_name, total_rows, total_partitions,
         ROUND(total_logical_bytes / POW(1024, 3), 2) AS logical_gib
  FROM `project_id.region-us.INFORMATION_SCHEMA.TABLE_STORAGE`
  WHERE table_schema = 'dataset_id' AND table_name IN ('orders', 'users');
  ```
- **Pre-Execution Cost Estimate (Partition Pruning Only)**:
  ```bash
  bq --location=US query --use_legacy_sql=false --dry_run 'SELECT ...'
  ```
- **Post-Execution Stage & Shuffle Spill Profile (Ground Truth Including Block Pruning)**:
  ```sql
  SELECT job_id, total_bytes_processed, total_bytes_billed, total_slot_ms,
         s.name AS stage_name, s.records_read, s.records_written,
         s.shuffle_output_bytes_spilled
  FROM `project_id.region-us.INFORMATION_SCHEMA.JOBS_BY_PROJECT`,
       UNNEST(job_stages) AS s
  WHERE job_id = '<JOB_ID>'
    AND creation_time >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 1 DAY);
  ```
