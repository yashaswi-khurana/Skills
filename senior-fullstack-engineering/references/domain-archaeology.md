# Domain Logic Discovery & Archaeology

## Table of Contents
1. Artifact Ground-Truth Hierarchy
2. DDD Verification Checklist
3. Chesterton's Fence Protocol
4. Characterization Testing Recipe

## 1. Artifact Ground-Truth Hierarchy
Verify domain rules from highest to lowest authority:
1. Database constraints (`UNIQUE`, `CHECK`, `FOREIGN KEY`, triggers, migrations)
2. Passing automated tests (unit, integration, E2E)
3. Runtime validation schemas (Zod/Joi/TypeBox) and immutable Value Objects
4. Error messages, HTTP status semantics, and audit events
5. Feature flags and runtime environment configs
6. Git commit history and PR descriptions
7. Comments, READMEs, and wikis (always date with `git blame` and verify)

## 2. DDD Verification Checklist
- **Ubiquitous Language:** List the 10-20 core business nouns from schemas/types.
  Flag homonyms (same term meaning different things across modules) and drift.
- **Bounded Contexts:** Identify module/service ownership boundaries and contract
  types (Shared Kernel, Conformist, ACL, Open-Host Service). Never leak internal
  entities across an OHS or bypass an ACL.
- **Tactical Fit:** Match existing style (Transaction Script, Active Record,
  Domain Model, Event Sourcing). Do not over-engineer simple CRUD.
- **Consistency Boundaries:** Distinguish atomic single-aggregate invariants from
  eventually consistent workflows (Outbox, Saga, Process Manager).

## 3. Chesterton's Fence Protocol
Before altering or deleting puzzling logic:
1. Run `scripts/git_archaeology.py <file>` and `git log -S "<literal>" -p`.
2. Check ownership concentration (>90% single author) and dormancy (>1 year) for
   knowledge decay.
3. Verify all callers, cron jobs, and external API consumers.
4. If rationale remains unclear, pin behavior with a characterization test and
   escalate via `assets/assumption-check-template.md`.

## 4. Characterization Testing Recipe (Feathers)
1. Call the target function in a test harness (break dependencies via seams).
2. Write an assertion expected to fail; run to observe actual output.
3. Scrub non-determinism (timestamps, UUIDs, map ordering).
4. Lock the observed output as the passing assertion and name the test after the
   observed behavior.
5. Verify the test fails when the branch is deliberately perturbed.
6. Never auto-approve updates to golden-master recordings; require human review.
