---
name: skill-forge
description: Designs, drafts, validates, and packages new agent skills (SKILL.md plus optional scripts/, references/, assets/). Use whenever the user wants to create, write, draft, scaffold, turn-a-workflow-into, review, audit, tighten, or fix the triggering of a skill, even if they only say "make this repeatable", "turn this into a skill", or "my skill never fires". Do NOT use for one-off tasks that will never repeat, for writing ordinary prompts or system prompts, or for building full agent frameworks and orchestrators.
---

# Skill Forge

Turns a broad goal into a reliable, repeatable SOP that an agent runs without hallucinating or drifting. A skill is passive: it teaches *how*; the host agent decides *when* and *what*.

## When NOT to use
- One-off task with no repeat value: just do the task.
- Authoring a general system prompt or persona.
- Building a multi-agent orchestrator, planner, or runtime. Skills never orchestrate.

## Workflow

Run phases in order. Do not draft before Phase 1 is confirmed.

### Phase 1: Capture intent
If the conversation already contains a workflow ("turn this into a skill"), extract answers from it first (tools used, step order, user corrections, formats). Ask only for gaps, max 4 questions, one message:

1. **Goal**: the one concrete job.
2. **Trigger**: phrases, file types, task types that should fire it. And what should *not*.
3. **Inputs**: required vs optional; what can be discovered from the environment.
4. **Output**: format and consumer (human, parent agent, machine).

Missing answer on a critical item: ask. Never invent it.
If the request bundles several jobs (e.g. analyze + deploy + optimize), propose splitting into separate skills before continuing.

### Phase 2: Decide the shape
Run the five-dimension design review in `references/design-dimensions.md` (read it now). Then decide:

| Need | Choice |
|---|---|
| Reasoning, review, writing, conventions | Pure `SKILL.md` |
| Exact math, regex/AST parsing, format conversion, log filtering, risky writes | Add `scripts/` |
| Large lookup data, schemas, per-variant guides | Add `references/` (loaded on demand) |
| Output templates, boilerplate | Add `assets/` |

Rule: Skill = decision-maker + SOP. Script = deterministic engine. Do not push mechanical work onto the model; do not build a script for judgment work.

### Phase 3: Pick degrees of freedom per step
- **Low** (destructive, compliance, syntax-strict): exact commands, rigid schemas, confirmation gates.
- **Medium**: parameterized templates or pseudocode.
- **High** (creative, analytical): principles and heuristics only.

Mixed is normal: rigid on API calls and formats, flexible on reasoning.

### Phase 4: Draft
Start from `assets/SKILL.template.md`. Required elements, in order:

1. **Frontmatter**: `name` (lowercase-hyphen slug, matches folder) and `description`.
   - Description = what it does + when to trigger + when not to. This is the *only* routing text loaded at boot, so put all trigger logic here, not in the body.
   - Make it slightly pushy: list adjacent phrasings the user might use without naming the skill's domain. Agents under-trigger far more than they over-trigger.
   - Keep under ~100 words; no marketing language.
2. **When NOT to use**: anti-triggers naming the neighboring skills or tasks it must not steal.
3. **Prerequisites & reconnaissance**: tool/binary checks (`command -v jq`), files to inspect, and a **truth path**: ordered lookup for each input ("check A, then B, then ask the user").
4. **Missing-input stop rule**: halt and ask; never mock placeholders.
5. **Ordered procedure**: numbered steps; mark order dependencies ("do not start step 3 until step 2 verified"). Point to scripts by relative path and say what to do with their output.
6. **Guardrails**: explicit "never" list (scope limits, no unrequested dependencies, no silent destructive actions). Escalation triggers requiring user approval (deleting, force-pushing, prod config, spending money).
7. **Fallbacks**: for each known failure mode, the next move. Default: read the error, fix root cause, retry once, then report honestly.
8. **Verification**: measurable definition of done (exit code 0, schema validates, file exists and parses, tests pass) plus a self-inspection step before handoff.
9. **Output contract**: exact headings/fields/format. Concrete beats descriptive: show a skeleton, not "return a structured summary".
10. **Handoff**: what was done, what was verified, what is unverified, and the suggested next action.

Writing rules:
- Under 500 lines. If approaching, move detail to `references/` and say exactly when to read each file.
- Reference files over 300 lines get a table of contents.
- Explain *why* behind a rule in one clause; reasoned rules generalize better than shouted MUSTs.
- Skip what the model already knows (basic programming, common tools). Spend tokens on gotchas, domain rules, edge cases.
- Imperative voice. One responsibility. Idempotent: rerunning on the same input must not duplicate files or corrupt state (check-then-write, overwrite deterministically).
- Never assume the runtime: verify binaries and paths exist before use.
- Filter tool output: scripts print summaries and failing lines, not 500-line logs.

### Phase 5: Validate
1. Run `python scripts/validate_skill.py <skill-dir>`. Fix every ERROR; consider every WARN.
2. Run the stress tests in `references/design-dimensions.md` (over-trigger, under-context, token footprint). Check the draft against `references/anti-patterns.md`.
3. Write 3 test prompts: one clear match, one borderline that should NOT trigger, one with missing inputs. Dry-run the skill against each (follow its instructions yourself, step by step) and confirm: correct trigger decision, stop-and-ask on missing input, output matches contract.
4. If the skill has scripts, run each once on a real sample and once on bad input; confirm graceful failure and concise output.
5. Show the user the draft plus test results. Iterate on feedback. Do not claim "validated" for any check you did not actually run.

### Phase 6: Package and hand off
1. Confirm the folder name equals the `name` field.
2. Zip: `cd <parent> && zip -r <name>.skill <name>/` (or deliver the bare `SKILL.md` for single-file skills).
3. Save to `/mnt/user-data/outputs/` and present with `present_files` when available.
4. Handoff message: what the skill does, how it triggers, files included, which validations ran and passed, known limits. Keep it short.

## Updating an existing skill
Preserve the original `name` and folder name. Copy to a writable path before editing (installed paths may be read-only). Diagnose first: under-triggering means fix the description; wrong behavior means fix procedure or add a guardrail; bloat means move content to `references/`. Make the smallest change that fixes the observed failure.

## Guardrails for this skill
- Never save, overwrite, or delete an installed skill without user approval of the draft.
- Never add scripts, dependencies, or reference files the skill does not need; each one is maintenance debt.
- Never put secrets, tokens, or user-private data into a skill file.
- Never write a skill that orchestrates other agents or expands beyond its single job.
- Never report validation passing without running it.

## Output contract (for a build session)
Final message uses this shape:

```
Skill: <name>
Purpose: <one sentence>
Triggers on: <3 short examples>  | Does not trigger on: <2 short examples>
Files: <tree>
Validated: <checks actually run, with result>
Not verified: <anything skipped, or "none">
Next step: <one concrete action for the user>
```
