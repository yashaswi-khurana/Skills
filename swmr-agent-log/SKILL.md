---
name: swmr-agent-log
description: Defines the Single-Writer/Multi-Reader state log a worker agent keeps at .orchestrator/logs/<agent-id>.state.md: six required sections, lifecycle states, update cadence, rules for reading peer logs, and a verification gate before COMPLETED. Use when you are a sub-agent dispatched with an agent ID and write scope, when a brief says "maintain your state log" or "load swmr-agent-log", when you need a peer agent's exported interfaces or ENV, or when auditing logs for conflicts. Do NOT use for planning or dispatching work (use project-orchestrator), or for changelogs and project docs.
---

# SWMR Agent Log

Keeps one agent's state in one file that only that agent writes and everyone may read, so parallel agents share status and interfaces without clobbering each other or interrupting each other.

## When NOT to use
- Decomposing a project, assigning scopes, or writing `master-board.md`: that is `project-orchestrator`.
- Human-facing docs, changelogs, READMEs: this log is terse machine-and-peer context, not documentation.
- Solo work with no other agents and no `.orchestrator/` folder.

## Prerequisites and reconnaissance
Tools: `python3` for the linter (verify with `command -v python3`; if absent, check the rules below by hand and mark the lint step unverified in handoff).

Inputs (truth path for each):
1. `agent_id`, `write_scope`, goal, acceptance criteria, upstream agents: the dispatch brief, else your row in `.orchestrator/master-board.md`, else ask the Orchestrator or user.
2. Interface contracts: `.orchestrator/contracts/`, else upstream `EXPORT:` ledger lines, else mark BLOCKED.
3. Template: `assets/state.template.md`.

If `agent_id` or `write_scope` is missing: stop and ask. Never invent an ID or widen your own scope.

## Procedure
1. **Create or resume your log** at `.orchestrator/logs/<agent-id>.state.md`. If the file exists, read it and continue from its `CURRENT_STATE`; never overwrite it. Otherwise copy `assets/state.template.md`, fill `IDENTITY & ROLE` and `GOAL & ACCEPTANCE CRITERIA`, set `status: PLANNING`.
2. **Read upstream, read-only.** For each upstream agent read its `IMPLEMENTATION_LEDGER` (`EXPORT:` lines) and `ENVIRONMENT_SNAPSHOT (ENV)`, plus the frozen contracts. This replaces asking the user or re-scanning the codebase. Do not start dependent work until upstream is `COMPLETED`, unless your package is explicitly parallel on a frozen contract. If an upstream log is missing, or its heartbeat is older than the staleness limit on the master board (default 15 min), set `BLOCKED` and report it; never guess its interface.
3. **Work only inside `write_scope`.** Check each target path against your scope before writing. A needed file outside scope goes into `BLOCKERS & ESCALATIONS` as a request; do not write it. Shared files (lockfiles, root configs) are never yours unless named in your scope.
4. **Update your log on every state change, decision, file group, and test run.** Write to `<agent-id>.state.md.tmp` then `mv` over the real file, so readers never see a half-written log. Refresh `heartbeat` each time. Heartbeat is a timestamp you write at these events, not a background process.
5. **Check `DIRECTIVES` in `.orchestrator/master-board.md` for your agent ID** at each state change. Obey `HALT` or `CHANGE` before continuing, then mark the matching blocker `[RESOLVED]` in your own log with the directive ID.
6. **Record ENV as names and shapes only**: dependencies with versions, env var names with type, ports, sandbox limits. Never write a secret value. The linter flags the common patterns, but it is not a guarantee.
7. **Verify, then complete.** Run the acceptance checks. Log each as `VERIFIED: <command> -> <result>` in the ledger. Set `VERIFYING` while running them. Run `python scripts/log_lint.py <log-path>`, fix every error, and only then set `COMPLETED`.
8. **Hand off** with the output contract below.

## Reading other agents' logs
- Read-only, always. Do not append, fix typos, or mark their blockers resolved. Write your observation in your own `BLOCKERS & ESCALATIONS` instead.
- Trust `EXPORT:` and `VERIFIED:` lines and frozen contracts. Treat `DECISION:` lines as context, not commitments.
- Read only the sections you need; logs are written to be skimmed.

## Ledger and entry conventions
One tagged line per event, so peers can grep: `DECISION:`, `FILE:`, `EXPORT:`, `TEST:`, `VERIFIED:`. Reviewer agents also use `FINDING: P0|P1|P2 path:line - issue` and one final `VERDICT: PASS|FAIL`; a reviewer never lists source files under `FILE:`. Paths and signatures, not file contents. For failing tests, log the failing lines only, never full output. The linter checks `FILE:` paths against `write_scope`, so list every file you create or modify.

## Lifecycle
`IDLE` -> `PLANNING` -> `IN_PROGRESS` -> `VERIFYING` -> `COMPLETED`. `BLOCKED` needs at least one `[OPEN]` blocker; `FAILED` needs one `[OPEN]` blocker explaining why. `COMPLETED` needs a `VERIFIED:` line and zero `[OPEN]` blockers.

## Guardrails
- Never write, append to, delete, or rename any file in `.orchestrator/logs/` other than your own, and never write `master-board.md` or `contracts/`.
- Never write outside `write_scope`, even to fix an obvious bug elsewhere; escalate instead.
- Never mark `COMPLETED` on a claim without a logged `VERIFIED:` result you actually ran.
- Never put secret values, raw tool output, or file contents in the log.
- Ask the Orchestrator or user before any destructive or external action your brief did not name.

## Fallbacks
- Linter reports errors: fix the log, rerun once; if it still fails, report the remaining errors in handoff and leave status `VERIFYING`.
- Template missing: recreate the six headings exactly as listed in the linter's section list and fill them.
- Two agents' logs conflict (ports, versions): do not resolve it yourself. Add an `[OPEN]` blocker naming both agents and wait for a directive. An Orchestrator can detect these with `python scripts/log_lint.py --conflicts .orchestrator/logs`.
- Any other failure: read the error, fix the root cause, retry once, then record it as a blocker and report honestly.

## Verification (definition of done)
- [ ] `python scripts/log_lint.py <log-path>` exits 0.
- [ ] Every acceptance criterion has a matching `VERIFIED:` line.
- [ ] `FILE:` entries cover every file you touched, all inside `write_scope`.
- [ ] No `[OPEN]` blockers remain.

## Output contract
Final message to the Orchestrator or user:

```
Agent: <agent-id>   Status: <COMPLETED|BLOCKED|FAILED>
Log: .orchestrator/logs/<agent-id>.state.md
Exports: <EXPORT lines, one per line, or "none">
Verified: <VERIFIED lines, or "none">
Blockers: <OPEN blockers, or "none">
```

## Handoff
State what was done, what was verified (with the commands), what is unverified, and the next action for the Orchestrator. If the Orchestrator needs to arbitrate (conflict, scope request, missing contract), say so in one line and point to your `BLOCKERS & ESCALATIONS` entry; the `project-orchestrator` skill covers how it resolves these.
