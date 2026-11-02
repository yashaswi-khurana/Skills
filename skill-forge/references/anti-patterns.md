# Skill Anti-Patterns

Check a draft against each row. Any hit needs a fix before delivery.

| Anti-pattern | Why it breaks | Fix |
|---|---|---|
| Acts as orchestrator (plans roadmaps, spawns side workflows) | Hijacks the host agent and the user's request | Do one job, yield back |
| Silent mocking of missing inputs | Failure hidden until runtime | Halt and ask |
| Skips reconnaissance | Edits files or conventions it never inspected | Add recon step with truth path |
| Assumes binaries/paths exist | Fails opaquely | `command -v` / existence check first |
| Log dumping (raw 500-line output) | Burns context, hides the signal | Script filters to failing lines and status |
| Lecturing on basics | Token bloat, no new information | Keep gotchas and domain rules only |
| Silent destructive actions | Irreversible damage | Confirmation gate and escalation triggers |
| Scope creep (reformat repo, bump deps) | Regressions elsewhere | Explicit scoped-path rule |
| Dependency bloat / needless abstraction | Maintenance debt | Standard library or direct implementation first |
| Declares done without checking | Reports hallucinations as success | Run test/lint/schema check; inspect output |
| Hides failures | Parent agent proceeds on false state | Report failure plainly with the error excerpt |
| Vague description | Never triggers or steals queries | What + when + when not; adjacent phrasings |
| Triggers in the body ("use this when...") | Body loads only after the decision | Move all trigger logic to description |
| God skill (analysis + deploy + optimize) | Unreliable, untestable | Split by single responsibility |
| Descriptive output spec ("a structured summary") | Inconsistent results | Exact headings/fields skeleton |
| Non-idempotent writes | Duplicates on rerun | Check-then-write, deterministic overwrite |
| Over-constraining creative steps / under-constraining fragile ones | Brittle or dangerous | Match freedom to fragility |
| Body over 500 lines | Context bloat | Move detail to references/ with read-when pointers |
