# Change Safety, Migrations & Code Review Checklist

## Table of Contents
1. Minimal Diffs & Legacy Seams
2. Expand-Contract Zero-Downtime Migrations
3. Idempotency, Concurrency & Performance
4. Google Engineering Practices Self-Review Checklist

## 1. Minimal Diffs & Legacy Seams
- Target one self-contained concern per diff (~100 LoC where practical).
- Separate refactors and formatting from behavior changes.
- Bundle tests in the same change as the code they verify; include at least one
  caller when adding a new internal API.
- For tangled legacy functions, prefer **Sprout** (new unit-tested helper called
  from insertion point) or **Wrap** (delegate to renamed legacy function).

## 2. Expand-Contract Zero-Downtime Migrations (PostgreSQL)
Never ship a breaking schema/API change alongside its consumer migration:
1. **Expand:** Add nullable column, new table, or additive API field. Create
   indexes with `CREATE INDEX CONCURRENTLY` (outside transaction block).
2. **Dual-Write:** Application writes both old and new fields (or DB trigger
   syncs); rollback remains safe.
3. **Throttled Backfill:** Migrate historical rows in small batches with sleeps
   to avoid table locks and replication lag.
4. **Read-Switch & Verify:** Switch reads to new column while retaining
   dual-write; add `NOT NULL` using `NOT VALID` check constraint + `VALIDATE
   CONSTRAINT` to avoid full table lock. Confirm zero legacy reads via metrics.
5. **Contract (Separate Release):** Stop writing old column, wait for lagging
   mobile/API consumers to sunset, then drop legacy column/endpoint.

## 3. Idempotency, Concurrency & Performance
- Key mutating webhooks/jobs on unique idempotency/event IDs inside transactions.
- Audit async handlers for TOCTOU races, double-spends, and lock-order deadlocks.
- Enforce bounded pagination, eliminate N+1 ORM queries, and set explicit
  timeouts on all outbound HTTP/DB calls (preventing CWE-770).

## 4. Google Engineering Practices Self-Review Checklist
1. **Design:** Right architectural layer and clean system fit?
2. **Functionality:** Serves end-users and future devs; edge cases & concurrency safe?
3. **Complexity:** Simplest solution; zero speculative generics?
4. **Tests:** Valid, isolated, maintainable, and verified to fail when code breaks?
5. **Naming:** Clear, domain-accurate identifiers?
6. **Comments:** Explain *why*, never restating *what*?
7. **Style:** Passes automated linter/formatter without unrelated churn?
8. **Docs:** Updated impacted READMEs/API contracts; stale docs flagged/removed?
