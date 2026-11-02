# Design Dimensions and Stress Tests

Contents: 1 Triggering, 2 Inputs, 3 Execution, 4 Verification, 5 Output, Stress tests, Prerequisite matrix

Answer every question for the skill being designed. Unanswered question = unresolved risk; ask the user or choose a default and state it.

## 1. Triggering and activation
- Crisp intent trigger: which keywords, file patterns (`.proto`, `Dockerfile`), task types, or request shapes fire it?
- Anti-triggers: which vaguely related requests must *not* fire it? Name the competing skill/task.
- Cheap decision: can the agent decide from the ~100-word description alone? If it needs to read files to know, the description is too vague.
- Note: agents only consult skills for tasks they cannot trivially do alone. Test triggers with substantive prompts.

## 2. Inputs and context
- Required vs optional inputs; minimum viable data.
- Provided vs discovered: what recon runs first (scan dir, read manifest, read env)?
- Truth path per input: ordered sources, last one is "ask the user".
- Missing-data protocol: ask, inspect, or fail fast. Never fabricate placeholders.
- Deterministic dependencies (git, jq, docker, pytest, ffmpeg): check presence before use.

## 3. Execution and workflow
- Strict step sequence; mark which steps depend on prior verification.
- Guardrails ladder: forbidden actions, scoped paths, permission level (read-only vs write), network scope.
- Rigid vs flexible split: rigid for APIs, schemas, formats; flexible for reasoning and explanation.
- Mechanical sub-tasks (parsing, math, conversion): delegate to a script.
- Escalation triggers: deletes, force pushes, prod config, external side effects, cost.

## 4. Verification and error recovery
- Exact definition of done (exit code, schema validation, tests, file parses).
- Failure handling: retry once, diff the error, fall back, or stop and report.
- Self-inspection before handoff. A tool call that did not throw is not proof of success.
- Remediation loop: interpret failure output, fix root cause, retry, then conclude. Cap attempts; never loop forever.

## 5. Output contract and handoff
- Format: machine-readable (JSON, patch) or prose; give the exact skeleton.
- Token-efficient: summarize, filter logs, show only actionable lines.
- Handoff: done / verified / unverified / next action.

## Stress tests
1. **Over-trigger**: take 3 borderline prompts from adjacent domains. Would the description fire? If yes, tighten it and add an anti-trigger.
2. **Under-context**: run in an empty or unfamiliar directory. Does it halt and ask, or invent files?
3. **Token footprint**: is every line carrying a constraint, gotcha, or domain rule? Delete generic advice.
4. **Idempotency**: run twice on the same input. Any duplicates, conflicting edits, or state drift?
5. **Failure injection**: break one dependency or input. Does it report honestly with a fallback?

## Prerequisite matrix
| Prerequisite | Why | Symptom if missing |
|---|---|---|
| Trigger + anti-trigger | Dictates activation | Fires randomly or never |
| Tool/permission bindings | Enables execution | Hallucinated actions, permission errors |
| Truth path | Standardizes discovery | Reads arbitrary irrelevant files |
| Verification criteria | Ensures correctness | Stops early, false success |
| Output contract | Predictable handoff | Parent agent cannot consume result |
