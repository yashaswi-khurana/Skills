# Living Artifact Templates

Three files maintained throughout every task. Copy these templates when creating each file.

## Contents
1. plan.md template
2. decision.md — ADR template and example
3. log.md — entry formats and example entries

---

## 1. plan.md Template

```markdown
<!-- STATUS: DRAFT — iteration 1 -->

# Plan: <task name>

## Problem Statement
<One paragraph: what problem is being solved, why it matters, and what "solved" looks like.>

## Scope Boundary
**In scope:**
- <explicit item>

**Out of scope** (prevents "while I'm here" scope creep):
- <explicit item>

## Functional Requirements
1. <concrete, testable requirement>
2. <concrete, testable requirement>

## Invariants (must never be violated)
- <invariant — state this as a falsifiable assertion>
- <invariant>

## Data Flow
```
input → [validate] → [transform] → [persist/return] → output
             ↓ invalid        ↓ error          ↓ error
         [reject with       [rollback +     [propagate with
          context]           cleanup]         context]
```

## External Dependencies

| Dependency | Purpose | Known failure modes | Mitigation |
|---|---|---|---|
| <name> | <why needed> | <how it can fail> | <how we handle it> |

## Rejected Dependencies

| Rejected | Reason |
|---|---|
| <name> | <specific technical reason — not "it was worse"> |

## Failure Mitigation Design
- **<failure scenario>**: <mitigation strategy — explicit, not vague>
- **<failure scenario>**: <mitigation strategy>

## Open Questions
(This section must be empty before the plan is locked.)
- [ ] <unresolved question>

## Self-Critique Log
**Iteration 1**: <what changed and why — be specific>
**Iteration 2**: <what changed and why>
```

<!-- Change status line to the following when locking: -->
<!-- STATUS: READ-ONLY — locked at iteration N -->

<!-- If unlocking later, change to: -->
<!-- STATUS: UNLOCKED — reason: <exact flaw found> — iteration N+1 -->
```

---

## 2. decision.md — ADR Template

One section per decision. Append; never overwrite or delete past ADRs.

```markdown
# Architectural Decision Records

---

## ADR-001: <decision title>

**Phase / Iteration**: <when this decision was made>
**Status**: Accepted

### Context
<What situation forced this decision? What constraints were in play? What would happen if no decision was made?>

### Decision
<What was chosen? Be specific enough that someone who wasn't there understands exactly what was decided.>

### Rationale
<Why this option and not another? What specific properties does it have that matter for this codebase?>

### Alternatives Considered

| Alternative | Why rejected |
|---|---|
| <option> | <specific technical reason — not "it was worse"> |
| <option> | <specific technical reason> |

### Consequences
**Positive**: <what improves as a result>
**Negative / Trade-offs**: <what gets harder — be honest>
**Risks**: <what could still go wrong with this decision>

---

## ADR-002: <next decision>
...
```

### Example ADR

```markdown
## ADR-001: Use raw SQL with prepared statements instead of an ORM

**Phase / Iteration**: Phase 1, iteration 2
**Status**: Accepted

### Context
The task requires writing and reading records from a PostgreSQL database. The
existing codebase uses GORM in other packages. Adding GORM here is the path of
least resistance. However, this service needs to handle write-heavy load with
precise control over transaction isolation levels.

### Decision
Use `database/sql` with `pgx` driver directly. All queries are hand-written and
prepared statements are used for all user-supplied parameters.

### Rationale
GORM's `Save()` behavior on UPDATE differs by record state in non-obvious ways
(it omits zero-value fields by default). This has caused silent data corruption
bugs in the past. Raw SQL makes the exact operation unambiguous. Failure modes
are 100% visible.

### Alternatives Considered

| Alternative | Why rejected |
|---|---|
| GORM | Non-obvious UPDATE behavior; hides N+1 queries in association loading |
| sqlx | Minor improvement over database/sql but adds a dependency for marginal gain |

### Consequences
**Positive**: exact query control; zero magic; all failure modes explicit; no N+1 risk
**Negative**: more boilerplate for schema changes; no auto-migration
**Risks**: SQL syntax errors caught at test time, not compile time — mitigated by integration tests
```

---

## 3. log.md — Engineering Journal

Append only. Never edit past entries. This is an audit trail.

```markdown
# Engineering Journal

---

## Entry 001 — Phase 1 / Recon
**When**: Phase 1, pre-planning
**What**: Completed codebase reconnaissance.
**Findings**: <language, test framework, existing artifacts found or not found>
**Observations**: <anything relevant noticed during recon>

---

## Entry 002 — Phase 1 / Iteration 1 — Initial Draft
**When**: Phase 1, iteration 1
**What**: Initial plan.md drafted.
**Thinking process**: <reasoning behind the initial approach>
**Self-critique findings**: <what the critique loop found — be specific>
**Changes made**: <what was added, removed, or restructured in the plan>

---

## Entry 003 — Phase 1 / Iteration 2 — Refined
**When**: Phase 1, iteration 2
**What**: Plan refined based on self-critique.
**Self-critique findings**: <specific issues found in iteration 2>
**Changes made**: <what changed>
**Remaining open questions**: <any still unresolved — must be empty before lock>

---

## Entry 004 — Phase 1 / Plan Lock
**When**: Phase 1 complete
**What**: plan.md locked — STATUS: READ-ONLY, iteration N.
**Why**: Self-critique loop completed with no new issues surfacing. All open questions resolved.
**Known accepted risks**: <any risks that were weighed and consciously accepted>

---

## Entry 005 — Phase 3 / Implementation Pass
**When**: Phase 3, implementation pass 1
**What**: <describe what was implemented>
**Plan adherence**: <did implementation match plan? any minor details noted?>
**Observations**: <anything noticed during implementation worth recording>
**Deferred items**: <out-of-scope things noticed — go here, not into the changeset>

---

## Entry 006 — Phase 3 / Hardening Pass A (External calls)
**When**: Phase 3, hardening pass A
**What**: Audited all external calls for timeouts, partial-success handling, retry policy.
**Changes made**: <specific changes — or "no changes">
**Result**: [changes made — stable | no changes — stable]

---

## Entry 007 — Phase 2 / Plan Unlock (if this happened)
**When**: Phase 3, pass 1
**What**: plan.md UNLOCKED.
**Exact flaw found**: <specific, not vague — what was discovered?>
**Impact**: Returning to Phase 1, iteration N+1. Implementation halted.
**Lines affected**: <what in the plan is invalidated>

---

## Entry 008 — Phase 4 / Adversarial Tests
**When**: Phase 4
**What**: Test suite written.
**Coverage**:
  - Happy path: COVERED
  - Boundary conditions: COVERED
  - Malformed inputs: COVERED
  - Error path coverage: COVERED
  - Concurrency/race: N/A — single-threaded by design; no shared mutable state
  - Resource exhaustion: COVERED — timeout and pool exhaustion tested
  - External dep failure: COVERED — all upstreams mocked for 500/429/timeout
  - Idempotency: COVERED
**Test failures found and fixed**: <what broke and how — or "none">
**Result**: All tests pass.
```
