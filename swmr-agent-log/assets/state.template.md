# STATE LOG: <agent-id>
<!-- Writer: <agent-id> only. Readers: all agents + Orchestrator. Keep terse: tags, paths, tables. Content inside HTML comments is ignored by the linter. -->

## IDENTITY & ROLE
- agent_id: <agent-id>
- skill: <invoked skill or agent name>
- work_package: <WPn>
- write_scope: <glob>, <glob>
- upstream: <agent-id>, <agent-id>  (or: none)
- downstream: <agent-id>  (or: none)

## GOAL & ACCEPTANCE CRITERIA
- goal: <one sentence>
- accept: <verifiable exit condition 1>
- accept: <verifiable exit condition 2>

## CURRENT_STATE
- status: PLANNING
- step: <active step>
- heartbeat: <ISO-8601 UTC, e.g. 2026-01-01T12:00:00Z>

## IMPLEMENTATION_LEDGER
<!-- One tagged line per event. Replace nothing here; append real lines below this comment.
- DECISION: <choice and one-clause reason>
- FILE: src/api/users.ts (created)
- EXPORT: GET /api/users -> src/api/users.ts (contract users-api v1)
- TEST: npm test -> 2 failing: users.spec.ts:14, :31
- VERIFIED: npm run build -> exit 0
-->

## ENVIRONMENT_SNAPSHOT (ENV)
<!-- Names and shapes only, never secret values. Append real lines below.
- dep: express@4.19.2
- env: DATABASE_URL (string, required)
- port: 3000 (api)
- sandbox: no outbound network
-->

## BLOCKERS & ESCALATIONS
<!-- Append real lines below.
- [OPEN] need users table schema | needs: db-agent EXPORT
- [RESOLVED] port 3000 clash | directive D2
-->
