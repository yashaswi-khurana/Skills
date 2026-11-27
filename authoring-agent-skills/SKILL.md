---
name: authoring-agent-skills
description: "Designs, scaffolds, audits, and validates production-quality Agent Skills (SKILL.md folders with optional references/, scripts/, assets/, and examples/) following the open AgentSkills.io specification and cross-platform best practices. Use whenever the user asks to create a new skill, turn a repeated workflow or conversation into a reusable skill, write or refactor a SKILL.md, optimize skill triggering descriptions, or validate a skill directory for Claude Code, OpenCode, Codex, Cursor, Copilot, Claude.ai, or the Claude API. Do not use for writing persistent repo context in CLAUDE.md or AGENTS.md, building MCP servers, configuring deterministic lifecycle hooks, or executing one-off tasks."
license: MIT
compatibility: "Portable AgentSkills.io skill; validation script requires Python 3.9+ (stdlib only, optional PyYAML) and runs offline."
metadata:
  author: agent-skills-architect
  category: meta-authoring
  version: "1.0.0"
allowed-tools: Read, Write, Edit, Glob, Grep, Bash(python3 scripts/validate_skill.py *)
---

# Authoring Agent Skills

## Target

Design, scaffold, audit, and validate a complete, production-quality Agent Skill directory (`<skill-name>/SKILL.md` plus optional `references/`, `scripts/`, `assets/`, and `examples/`) that conforms to the AgentSkills.io specification and the user's chosen target harness.

## Inputs

Collect or extract from the current conversation the following required inputs:

- **Task automated**: Concrete multi-step workflow, domain playbook, or artifact transformation the skill codifies.
- **Target platform**: One of `portable`, `claude-code`, `opencode`, `claude-api`, `claude-ai`, `codex`, `cursor`, or `copilot`.
- **Trigger and non-trigger boundaries**: Representative user phrasings that should activate the skill and near-miss requests that must not activate it.
- **Available inputs and tools**: Files, variables, CLI binaries, or MCP tools the skill relies on.
- **Desired output**: Exact format, file location, and tone of the skill's deliverable.
- **Risk level**: `read-only`, `writes-files`, `destructive`, or `production`.
- **Installation scope**: `project-local` or `global`.

**Stop-and-ask rule:** If any required input is missing and cannot be inferred unambiguously from the conversation history or workspace files, STOP AND ASK up to 5 concise, high-impact questions before proceeding to design or file generation. Never silently invent destructive permissions, target harnesses, or external tool dependencies.

## Guardrails

- NEVER overwrite, rename, or delete an existing skill directory without explicit user confirmation after showing the target path.
- NEVER write secrets, API keys, tokens, credentials, or machine-specific absolute paths into any skill file.
- NEVER suppress command stderr or discard error output; every check must surface raw diagnostics.
- Keep `SKILL.md` concise (target under 300 lines; strict hard ceiling 500 lines) because the entire body loads into the agent context window upon activation.
- Keep all relative links forward-slash formatted and strictly one level deep from `SKILL.md` so agents do not trigger partial preview reads on nested reference chains.
- Omit time-sensitive phrasing (such as year-bounded rules) so skills remain durable without silent decay.

## Procedure

1. **Inspect existing workspace context.** Use `Glob` and `Grep` to check whether a skill with a colliding name or overlapping trigger description already exists in `.agents/skills/`, `.claude/skills/`, or `.opencode/skills/`.
2. **Run the fit check.** READ [the architecture fit and patterns guide](references/architecture-fit-and-patterns.md). Determine whether the request belongs in a Skill, `CLAUDE.md`/`AGENTS.md`, scoped rules, an MCP server, a subagent, or a deterministic hook. If it should not be a skill, state the one-line verdict with the recommended alternative and stop.
3. **Conduct the targeted interview.** Extract answers already present in the prompt or conversation history. Ask up to 5 targeted questions for missing brief items that alter architecture, frontmatter fields, or risk gating. Wait for the user's answers before continuing.
4. **Present the design summary and pause at User Verification Gate 1.** Propose the skill name (gerund kebab-case), one-line purpose, exact file tree, content split (`SKILL.md` vs. `references/` vs. `scripts/` vs. `assets/` vs. `examples/`), and degree of freedom per step (exact script, parameterized template, or heuristic guidance). Wait for user approval before writing files.
5. **Select platform-valid frontmatter.** READ [the platform frontmatter reference](references/platform-frontmatter.md). Choose only frontmatter keys supported by the target platform, apply least-privilege `allowed-tools`, and set `disable-model-invocation: true` for destructive or production-affecting skills on harnesses that support it (or document the harness-native equivalent).
6. **Draft all skill files.** READ [the skill scaffold template](assets/skill-template.md) and, when a concrete reference helps calibrate conciseness, READ [the worked pull-request review example][worked-example]. Write `SKILL.md` as a concise orchestrator and offload dense references (>100-line files require a top Table of Contents), deterministic logic (`scripts/`), templates (`assets/`), and single-case examples (`examples/`) into separate files.
7. **Execute the deterministic validation loop.** EXECUTE `python3 scripts/validate_skill.py <skill-dir> --platform <target-platform>`. Review every reported error and warning.
8. **Run the manual quality self-review.** Check all 14 items in the final checklist (least-privilege tools, stop-and-ask rule, imperative unambiguous steps, retry cap and escalation, gotchas, output template, destructive-action gating, and security review of any bundled scripts per [the architecture fit and patterns guide](references/architecture-fit-and-patterns.md)).
9. **Draft trigger, near-miss, and end-to-end test prompts.** READ [the evaluation suite template](assets/eval-suite-template.json). Produce 3 realistic should-trigger prompts, 3 tricky near-miss should-not-trigger prompts, and 2 end-to-end tasks with concrete expected outcomes.
10. **Deliver the final package.** Emit the structured output defined under Outputs with exact install paths from [the platform frontmatter reference](references/platform-frontmatter.md).

## User Verification Gates

- **Gate 1 (Before drafting):** Confirm missing brief answers (Step 3) and approve the design summary (Step 4) before creating files.
- **Gate 2 (Before overwriting):** If `<skill-dir>` already exists on disk, display the existing path and require explicit confirmation before modifying or replacing files.
- **Gate 3 (Destructive target skills):** If the skill being authored executes destructive or production actions, confirm the exact confirmation gate wording and invocation lock (`disable-model-invocation: true` or harness policy) with the user.

## Validation Loop

Run this closed loop after drafting or editing any file in `<skill-dir>`:

1. EXECUTE `python3 scripts/validate_skill.py <skill-dir> --platform <target-platform>`.
2. If the script exits with code `0` and all manual checklist items pass, exit the loop and proceed to Step 9.
3. If the script exits with code `1` (validation failure) or manual checks fail, fix the exact reported defects using `Edit` and re-run Step 1.
4. Repeat for a **maximum of 3 retries**.

## Error Handling and Escalation

- **Validation script failure after 3 retries:** Stop editing, report the exact failing checks, file paths, and verbatim stderr/stdout from `scripts/validate_skill.py`, explain the unresolved conflict, and ask the user how to proceed.
- **Missing Python runtime or environment error (exit code `2`):** Report the exact command output without guessing. Fall back to manual inspection against every rule in [the platform frontmatter reference](references/platform-frontmatter.md), and flag in the checklist that automated script validation was skipped.
- **Overlapping existing skill detected:** Present the colliding skill's name and description and ask whether to narrow triggers, merge workflows, or proceed with distinct boundaries.

## Gotchas

- **Unquoted bracket placeholders in YAML:** Writing `description: [TODO: ...]` parses as a YAML list instead of a string and breaks validators. Always quote placeholder strings.
- **UTF-8 BOM at byte 0:** Saving `SKILL.md` with a UTF-8 byte-order mark causes loaders such as Claude Code to silently ignore the skill. Always write plain UTF-8 without BOM.
- **Non-spec top-level frontmatter keys:** Placing `version:`, `author:`, or Claude Code extensions (`context`, `hooks`, `user-invocable`) at the top level causes `skills-ref`, Claude.ai ZIP uploads, and Claude API uploads to reject the skill. Nest custom metadata under `metadata:` when portability is required.
- **Passive or vague descriptions:** Descriptions like `"Helps with reports"` consistently undertrigger. Write in the third person, name concrete file types and verbs, include assertive `"Use when..."` language, and add `"Do not use for..."` negative boundaries.
- **Case-sensitive filename:** Naming the file `skill.md` instead of exact uppercase `SKILL.md` breaks discovery on case-sensitive filesystems and strict loaders.
- **Nested reference chains:** Linking from `references/a.md` to `references/b.md` causes agents to run partial reads and miss rules. Link every supporting file directly from `SKILL.md`.
- **Passive `context: fork` skills:** A forked Claude Code skill with only guidelines and no concrete task returns empty output; always pair `context: fork` with explicit actionable steps.
- **OpenCode discovery cache:** Newly created skill folders may not appear in an active OpenCode session until the user runs `opencode reload` or restarts the service.

## Outputs

Return only the structured sections below without conversational preamble or postscript filler:

```markdown
1. Fit-check verdict: <PASS or STOP + one-line rationale>
2. Design summary: <skill name, one-line purpose, file tree, file allocation, degrees of freedom>
3. Files: <each file headed by relative path in its own fenced block>
4. Checklist results: <PASS/FAIL table covering all 14 checklist items>
5. Test prompts: <3 should-trigger, 3 near-miss should-not-trigger, 2 end-to-end tasks with expected results>
6. Install note: <exact project-local and global paths for the target harness>
```

## Definition of Done

The task is complete only when all conditions hold:

- Fit check passed and user approved the design summary (or provided explicit defaults).
- Every planned file exists under `<skill-name>/` with UTF-8 encoding (no BOM) and valid relative links.
- `python3 scripts/validate_skill.py <skill-dir> --platform <target-platform>` exited with code `0` (0 errors).
- All 14 final checklist items are verified and reported as PASS.
- 3 trigger prompts, 3 near-miss prompts, 2 end-to-end test tasks, and exact install instructions are delivered.

## Cleanup and Idempotency

- `scripts/validate_skill.py` is strictly read-only, creates no temporary files, and is safe to re-run unlimited times.
- Remove any scratch or draft files before completion so `<skill-name>/` contains only production skill artifacts.
- Re-running this skill on an existing `<skill-name>/` operates in audit-and-update mode after Gate 2 confirmation without duplicating files or leaving stale references.

[worked-example]: examples/reviewing-pull-requests-example.md
