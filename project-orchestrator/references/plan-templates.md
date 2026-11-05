# Plan Templates

Contents: 1 plan.json, 2 master-board.md, 3 interface contract, 4 dispatch brief, 5 directive and arbitration entry

Read this when drafting the plan (step 4 onward). Copy a template, fill it, never leave `<...>` placeholders.

## 1. plan.json (input to `scripts/plan_dag.py`)

```json
{
  "objective": "one sentence",
  "requirements": [
    {"id": "R1", "text": "users can sign in", "acceptance": "POST /login returns 200 with token; UI shows dashboard"}
  ],
  "packages": [
    {
      "id": "WP0", "kind": "contract", "title": "API contract", "owner": "orchestrator", "skill": "none",
      "depends_on": [], "write_scope": [".orchestrator/contracts/**"],
      "covers": [], "acceptance": "contract frozen at v1"
    },
    {
      "id": "WP1", "kind": "build", "title": "Auth API", "owner": "be-1", "skill": "backend-skill",
      "depends_on": ["WP0"], "write_scope": ["src/api/**", "tests/api/**"],
      "covers": ["R1"], "acceptance": "npm test api passes; endpoints match contract v1"
    },
    {
      "id": "RV1", "kind": "review", "title": "Review WP1", "owner": "reviewer-1", "skill": "best reviewer skill found",
      "reviews": ["WP1"], "depends_on": ["WP1"], "write_scope": [".orchestrator/reviews/RV1/**"],
      "covers": [], "acceptance": "VERDICT logged; every P0/P1 finding resolved or escalated"
    },
    {
      "id": "WP9", "kind": "integration", "title": "Integrate", "owner": "orchestrator", "skill": "none",
      "depends_on": ["RV1"], "write_scope": [".orchestrator/master-board.md"],
      "covers": [], "acceptance": "full build and tests green"
    }
  ]
}
```

Rules: `kind` is contract, build, review or integration. Every build package needs a review package by a different owner (an agent that did not build it, ideally running a dedicated reviewer skill). Add `"review_waiver": "reason"` at top level only when the user approved skipping review. `owner` is the future agent ID (lowercase-hyphen). `write_scope` is never empty. `depends_on` lists package IDs. Contract-definition packages are owned by `orchestrator` and sit in wave 0.

## 2. master-board.md (Orchestrator writes; everyone reads)

```markdown
# MASTER BOARD
<!-- owner: orchestrator. Workers read only. Status columns are mirrors of worker logs; logs are the truth for agent state. -->
- updated: <ISO-8601 UTC>
- stale_after_minutes: 15

## OBJECTIVE
<one sentence>

## REQUIREMENTS
| id | requirement | acceptance | covered_by |
|---|---|---|---|

## CONSTRAINTS
<!-- hard project rules found in recon: fixed roles, limits, approval gates. Quote the source file. -->
| rule | source | effect on plan |
|---|---|---|

## CAPABILITY MATRIX
| WP | needed capability | assigned skill/agent | fit (OK / ADHOC / GAP) | reason if generic over specialist |
|---|---|---|---|---|

## WAVES AND WORK PACKAGES
| wave | WP | agent-id | depends_on | write_scope | state (mirror) | synced |
|---|---|---|---|---|---|---|

## CONTRACTS
| name | version | path | status (DRAFT / FROZEN) |
|---|---|---|---|

## RESOURCE REGISTRY
| resource (port, db, env key) | value or name | owner |
|---|---|---|

## DIRECTIVES
| id | target agent | directive (HALT / RESUME / CHANGE) | detail | issued |
|---|---|---|---|---|

## ARBITRATION LOG
<!-- append-only -->
```

## 3. Interface contract (`.orchestrator/contracts/<name>.md`)

```markdown
# CONTRACT: <name> v<N>   status: FROZEN
- producer: <agent-id>   consumers: <agent-id>, <agent-id>
- shared paths: <dirs both sides read, e.g. src/types/**>
## Interface
<API routes with request/response schemas, or data types, or file formats>
## Errors and edge cases
<status codes, nullability, ordering guarantees>
## Change rule
Only the Orchestrator edits this file. A change bumps the version and issues a CHANGE directive to every consumer.
```

## 4. Dispatch brief (one per agent; paste as the sub-agent's task)

```markdown
Load skill `swmr-agent-log` first and follow it.
agent_id: <agent-id>          work_package: <WPn>          skill to use: <skill or agent>
Goal: <one sentence>
Acceptance (each must end up as a VERIFIED: line in your log):
- <criterion>
write_scope (the only paths you may write): <globs>
Read-only inputs: contracts <names>; upstream logs <agent-ids>; master board DIRECTIVES for your ID
Do not touch: shared files (<lockfiles, root configs>); other agents' logs
Escalate (BLOCKERS entry, then stop that step): out-of-scope file needed, contract gap, port/version clash
Log: .orchestrator/logs/<agent-id>.state.md
```

## 4b. Reviewer brief (adds to the standard brief)

```markdown
Load skill `swmr-agent-log` first, then load reviewer skill `<name>`.
Review: <WPn> by <author agent-id>. You did not build it; never edit its files.
Read: the author's log (FILE:, EXPORT:, VERIFIED: lines), the contract, the changed files, the tests.
Write only: your own log and .orchestrator/reviews/<RVn>/**.
Log one `FINDING: P0|P1|P2 path:line - issue` per problem, re-run the author's cited VERIFIED command yourself,
then one `VERDICT: PASS` (no P0/P1 left) or `VERDICT: FAIL`.
```

## 5. Directive and arbitration entry

Directive row: `| D<n> | <agent-id> | HALT | stop step "<step>"; port 3000 clash with <other-id> | <ISO time> |`
Resume row: `| D<n+1> | <agent-id> | RESUME | use port 3001; registry updated | <ISO time> |`

Arbitration log line:
`- <ISO time> A<n> | conflict: <what, between which agents> | evidence: <log lines read> | decision: <choice> | why: <one clause> | directives: D<n>, D<n+1>`

Resolution order for conflicts: frozen contract wins; then the resource's earlier claimant keeps it; then the change with smaller blast radius wins. If resolving needs a contract or acceptance-criteria change, ask the user.
