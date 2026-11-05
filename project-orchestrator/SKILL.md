---
name: project-orchestrator
description: Turns a complex multi-component project into a validated execution plan: capability inventory with gap detection, task DAG with parallel waves, interface contracts, per-agent write-scope ownership, and an Orchestrator-owned .orchestrator/master-board.md. Use when a request spans several specialties or components (frontend + backend + infra, multi-service builds, cross-repo migrations) and could be split across sub-agents, or the user says "plan and parallelize", "split this across agents", "coordinate sub-agents", "break this project into work packages". Do NOT use for single-file or single-skill tasks, one-agent refactors, executing one work package, or for keeping a worker's own state log (use swmr-agent-log).
---

# Project Orchestrator

Plans a multi-agent build and maintains the master board. The host agent does the dispatching; this skill makes the plan, the boundaries, and the arbitration rules explicit so parallel agents integrate without collisions.

## When NOT to use
- One agent can finish it in one pass: just do it.
- You are a dispatched worker: load `swmr-agent-log` and work your package; do not re-plan.
- Building the product itself: this skill produces a plan and board, never application code.

## Companion skill
Workers keep their state with `swmr-agent-log`. Load it yourself before step 6 (you read and lint logs with it), and put "Load skill `swmr-agent-log` first" at the top of every dispatch brief. Skills cannot run each other; loading is done by the host agent following these instructions. That skill's own linter is the one referred to below as `log_lint.py`, in that skill's scripts folder.

## Prerequisites and reconnaissance
Tools: `python3` (verify with `command -v python3`). If absent, check the DAG and scope overlaps by hand and mark that check unverified in handoff.

Inputs (truth path):
1. Objective and acceptance criteria: user message, else spec/README/issue files in the workspace, else ask.
2. Available skills and agents: the capability index (step 2), cross-checked against the skill list the host already shows you. If the host lists something the index lacks, register it or fix the roots. Also note which sub-agent types the host can spawn; if it cannot spawn any, say so in the plan message.
3. Existing state: if `.orchestrator/` exists, read `master-board.md` and the logs first and resume. Never regenerate over a live board.
4. Project constraints: read `AGENTS.md`, `GEMINI.md`, `CLAUDE.md`, `.agents/rules`, and any progress or contract doc the user points at. Record hard rules (fixed role topology, max agents or repair attempts, approval gates, no manual substitution) under CONSTRAINTS on the board.

If the objective or a critical acceptance criterion is still unknown: stop and ask. Never invent requirements.

## Procedure
1. **Requirements.** List atomic requirements R1..Rn, each with a checkable acceptance line. Merge duplicates; flag ambiguities as questions, not assumptions.
2. **Capability index.** Run `python scripts/skill_index.py update` once at the start. The first run builds `.orchestrator/index/capabilities.json`; later runs re-read only new or changed files, and every query refreshes it first, so tools introduced mid-project are picked up without a rescan. Register spawnable sub-agent types that are not files on disk with `skill_index.py add --name N --kind agent --desc "..."`. For unusual locations use `update --discover` or `ORCH_SKILL_ROOTS=dir1:dir2`. Never read each skill to inventory it.
3. **Match capabilities and find gaps.** For each package run `python scripts/skill_index.py query "<package title and acceptance>" --top 3`, or let `plan_status.py` do it (step 8). Choose by fit: `STRONG` take the top result; `CLOSE` open the top two descriptions and pick on fit; `WEAK` or `NONE` is a gap. Never choose from memory or by name, and open a chosen skill's body only after choosing. For a review package pass `--exclude` with the author's skill so a different capability reviews it. Choosing a generic worker over a higher-ranked specialist needs a one-clause reason in the matrix. **Fixed roles:** if CONSTRAINTS fix the role topology, keep it: do not silently ignore or override it. Attach the matched specialists to the matching role's brief, in package order. If parallel specialists would clearly help (independent packages behind a frozen contract), say so in the plan message and ask before changing the topology. If a required role cannot be spawned and CONSTRAINTS forbid manual substitution, stop and ask. **Gaps:** if it touches security, payments, production, or data deletion, or sits on the critical path, ask the human before execution. Otherwise write an ad-hoc worker profile (a brief with explicit constraints) and mark it `ADHOC` on the board and in handoff.
4. **Decompose.** Write `.orchestrator/plan.json` (schema in `references/plan-templates.md`). A package has one owner, one acceptance condition, and one write scope. Put contract-definition packages in wave 0. Every build package gets a `review` package owned by a different agent than its author, with its capability chosen by the same index query, read-only on source (its scope is `.orchestrator/reviews/<WP>/**`), and the integration package depends on every review. Only the user can waive this (`review_waiver`). Run `python scripts/plan_dag.py .orchestrator/plan.json`. Do not continue until it exits 0; fix cycles, uncovered requirements, and flagged overlaps.
5. **Contracts and scopes.** For every pair of agents that integrate (frontend and backend, service and database), write a frozen contract in `.orchestrator/contracts/` (template in `references/plan-templates.md`) before either starts. Give shared files (lockfiles, root configs, CI) to exactly one owner, or schedule them as a serial package. Parallel agents never share a write path.
6. **Board and approval.** Create `.orchestrator/master-board.md` from the template. Ask the user to approve before dispatch if there is an unresolved gap, or any package deletes data, changes production config, spends money, or contacts external systems. Otherwise state the plan in your reply and proceed.
7. **Dispatch (host agent).** Launch each wave in parallel, one brief per agent from the template, with its scope and contract references. Do not start a package until every dependency's log shows `COMPLETED`, passes the linter, its `VERIFIED:` evidence is credible, and, for build packages, its review logged `VERDICT: PASS`.
8. **Monitor.** At each wave boundary and whenever an agent reports: run `python scripts/plan_status.py`. It shows the current wave, which packages are ready, awaiting review, needing repair, or blocked, and ranked capability suggestions for each ready package (new tools are indexed on the way). Packages you own (contracts, integration) are finished by appending their id to `.orchestrator/done.txt`. Then read the logs, run `log_lint.py` on each, and update the board's status mirrors. Only you write the board. Use `log_lint.py --conflicts .orchestrator/logs` for port and version clashes, and `log_lint.py --orphans .orchestrator/logs` from the repo root for files changed outside every scope.
9. **Arbitrate.** On a conflict or an agent's scope request: (a) issue a `HALT` directive for the affected step; (b) decide using the resolution order in `references/plan-templates.md`; (c) update the resource registry; (d) append an arbitration line; (e) issue `RESUME` or `CHANGE`. Workers acknowledge in their own logs. Never edit a worker's log to resolve anything.
10. **Review gate and failures.** A reviewer logs one `FINDING:` line per issue and one `VERDICT: PASS|FAIL`. On `FAIL`, send the findings to the author as a repair brief, then re-review, up to the repair limit in CONSTRAINTS (default 3), then ask the user. Neither you nor the author may review that work. On `FAILED`: read its blockers, retry once with a revised brief or a different capability, then re-plan downstream packages or ask the user.
11. **Integrate and close.** The last wave is an integration package with its own acceptance (build, tests, end-to-end check). Re-run its cited command yourself when it is cheap. Close only when every requirement has passing evidence.

## Guardrails
- Never dispatch without an ownership map, frozen contracts for integrating components, and a clean `plan_dag.py` run.
- Never write inside `.orchestrator/logs/`. Never put secret values on the board or in contracts.
- Never accept `COMPLETED` without a passing lint and a `VERIFIED:` line.
- Never accept a build package without an independent review, and never review it yourself or with its author's persona.
- Never pick a capability by remembered name; rank it from the index each time. Never skip a higher-ranked specialist silently, and never break a project's fixed constraints without the user's yes.
- Never widen the user's scope, bump dependencies, or restructure the repo unless a package says so.
- Do not delete or reset `.orchestrator/` without user approval.
- Ask the user before any destructive, production, external, or paid action not already approved in step 6.

## Fallbacks
- Index is empty or misses known skills: run `skill_index.py update --discover`, then `python scripts/scan_capabilities.py --discover` to see raw discovery, then register the host's own list with `skill_index.py add`, then ask the user for the folder. If still nothing, plan sequential host work and say so.
- Index file corrupt: delete `.orchestrator/index/` and run `update`; re-add any host-registered agents.
- `plan_dag.py` flags a conservative overlap that is genuinely disjoint (for example `src/*.py` and `src/a/x.py`): narrow one glob to a deeper path so the check passes, rather than ignoring the error.
- An agent goes silent (heartbeat older than `stale_after_minutes`): ask it to report once, then mark the package `FAILED` per step 10.
- Any other failure: read the error, fix the root cause, retry once, then report it honestly.

## Verification (definition of done)
- [ ] `plan_dag.py` exits 0 on the final plan.
- [ ] Every build package has a review with `VERDICT: PASS` from an agent that did not build it (or a user-approved waiver on the board).
- [ ] Every package shows its index match and verdict, or a stated reason for none; CONSTRAINTS are respected or explicitly waived by the user.
- [ ] Board lists every requirement with evidence or an explicit `OPEN` status.
- [ ] Every `COMPLETED` package passed `log_lint.py` and has `VERIFIED:` evidence.
- [ ] `log_lint.py --conflicts` reports none; `--orphans` reports none (or each is explained).
- [ ] Integration package acceptance met, or listed as unmet in handoff.

## Output contract
Plan-stage message (before dispatch):

```
Plan: <objective, one line>
Index: <N entries, M new this run; per package: chosen capability + verdict STRONG|CLOSE|WEAK>
Constraints: <fixed roles, limits, gates found, or "none">
Spawn: <can spawn: yes (types) | no -> sequential host work>
Waves: <wave 0: WP(agent), ... | wave 1: ...>
Reviews: <each build WP -> reviewer agent + skill, or user-approved waiver>
Gaps: <none | WPn: GAP/ADHOC, decision needed or taken>
Contracts: <name vN FROZEN, ...>
Approval needed: <yes: why | no>
Board: .orchestrator/master-board.md
```

Final message (after integration):

```
Result: <DONE | PARTIAL | BLOCKED>
Requirements: <R1 PASS (evidence), R2 OPEN (reason), ...>
Reviews: <WPn: PASS|FAIL by reviewer, repairs used>
Arbitrations: <count, one line each>
Not verified: <anything unchecked, or "none">
Next step: <one concrete action>
```

## Handoff
State what was planned and dispatched, what each agent verified (cite commands), what is unverified or `ADHOC`, and the one next action for the user.
