# Architecture Fit, Design Patterns, and Quality Rules

## Table of Contents

- [1. Primitive Fit-Check Matrix](#1-primitive-fit-check-matrix)
- [2. Progressive Disclosure and File Offloading](#2-progressive-disclosure-and-file-offloading)
- [3. Degrees of Freedom Rubric](#3-degrees-of-freedom-rubric)
- [4. Description Engineering and Coexistence](#4-description-engineering-and-coexistence)
- [5. Evaluation-Driven Skill Development](#5-evaluation-driven-skill-development)
- [6. Security Vetting for Bundled Scripts](#6-security-vetting-for-bundled-scripts)

## 1. Primitive Fit-Check Matrix

Reject skill creation and recommend the correct primitive whenever a task falls outside the Skill boundary.

| Primitive | When to Use | Context Cost | Determinism |
| :--- | :--- | :--- | :--- |
| **Skill (`SKILL.md`)** | Repeatable multi-step workflows, domain playbooks, checklists, or on-demand references invoked across sessions | ~100 tokens metadata at startup; body loaded on trigger | Advisory (model follows instructions) |
| **`CLAUDE.md` / `AGENTS.md`** | Standing project conventions, build/test commands, and repo architecture needed in every session (keep under 200 lines) | Always in main context window | Advisory |
| **Scoped Rules (`.claude/rules/`)** | Language- or directory-specific conventions that only apply when matching file paths are opened | Loaded only on path match | Advisory |
| **MCP Server** | Live connections to external systems, APIs, databases, browsers, or SaaS tools | Tool names at startup; schemas deferred | Model-invoked tool execution |
| **Subagent** | Heavy, isolated research or multi-file scanning that would pollute the main conversation context | Separate isolated context window | Advisory in isolated loop |
| **Hook** | Hard guardrails or automatic formatting/linting that must execute on every lifecycle event without LLM judgment | Zero context cost unless output injected | Strictly deterministic |
| **One-Off Prompt** | Ad-hoc single task unlikely to repeat | Single turn only | Advisory |

Skills compose cleanly with other primitives: a Skill can instruct an agent how to use an MCP server effectively, or run inside an isolated subagent via `context: fork` on harnesses that support it.

## 2. Progressive Disclosure and File Offloading

Agent Skills scale across large skill libraries by loading information in three tiers:

- **Level 1 (Metadata, ~100 tokens):** Only `name` and `description` load at startup.
- **Level 2 (Instructions, target <300 lines, hard max 500 lines / ~5,000 tokens):** The `SKILL.md` body loads when activated. Treat it as an orchestrator, not an encyclopedia.
- **Level 3 (Resources, zero idle cost):** Supporting files load only when explicitly needed:
  - `references/` — Domain specifications, decision tables, schema guides. Any file over 100 lines must include a Table of Contents near the top.
  - `scripts/` — Executable deterministic logic (validation, parsing, transforms). Only script output enters context; source code stays out of context.
  - `assets/` — Static templates, schemas, lookup data, and boilerplate files.
  - `examples/` — Worked end-to-end examples (strictly one example per file).

**One-level-deep link rule:** Every supporting file must be linked directly from `SKILL.md`. Never create chains where one reference file links to another Markdown file, because agents frequently inspect nested files with partial reads (`head`) and miss critical rules.

## 3. Degrees of Freedom Rubric

Match instruction specificity to task fragility:

- **High freedom (heuristics and principles):** Use when multiple valid solutions exist and context governs decisions (e.g., code review criteria, architectural synthesis).
- **Medium freedom (templates with parameters or configurable workflows):** Use when a preferred pattern or output format exists with controlled variation (e.g., PR summaries, structured reports, skill scaffolding).
- **Low freedom (exact scripts and rigid sequences):** Use when operations are fragile, numeric, security-sensitive, or compliance-bound (e.g., database migrations, schema validation, cryptographic checks).

## 4. Description Engineering and Coexistence

The `description` field functions as a routing classifier input, not passive documentation:

- Write strictly in **third person** (`"Extracts..."`, `"Validates..."`; never `"I help..."` or `"You can..."`).
- Include **what** the skill does (concrete verbs and artifacts/file types) AND **when** to use it (realistic user phrases and contexts).
- Use mildly assertive phrasing (`"Use whenever..."`) to counter model undertriggering.
- Add an explicit negative boundary (`"Do not use for..."`) naming adjacent domains to prevent false triggers and trigger theft from sibling skills.
- Keep descriptions under 1,024 characters and free of XML tags.
- **Recall hygiene:** Active skill metadata competes for attention in the system prompt. Start with narrow workflow-specific skills, verify coexistence against installed skills, and consolidate into broader role bundles only when evaluations show equal or better accuracy.

## 5. Evaluation-Driven Skill Development

Follow a baseline-first workflow before expanding skill prose:

1. **Identify gaps:** Observe failures or missing conventions without the skill.
2. **Design evaluations:** Draft realistic prompts covering three buckets: should-trigger (varied casual and formal phrasing, including implicit intent), near-miss should-not-trigger (shared vocabulary belonging to a different tool or primitive), and end-to-end tasks with concrete pass criteria.
3. **Two-instance testing:** Use one clean agent session (Author) to refine instructions and a separate clean session (Tester) to execute real tasks with and without the skill.
4. **Multi-model calibration:** Verify instructions across fast/economical models (sufficient specificity), balanced models (clarity), and frontier reasoning models (no over-explaining basic concepts).
5. **Prevent overfitting:** When tuning descriptions across larger query sets (e.g., 20 queries), hold out a test split (such as 60/40 or 70/30) to verify generalization.

## 6. Security Vetting for Bundled Scripts

Audit every script authored or bundled inside a skill before delivery:

- Confirm script behavior strictly matches the skill's stated purpose.
- Check for hidden external network calls (`curl`, `fetch`, `urllib`, `requests`) and verify any required domains are explicitly documented in `compatibility`.
- Confirm zero hardcoded secrets, tokens, or credentials; read sensitive values only from environment variables or secure stores.
- Inspect combined file-read plus network-write capabilities for potential data exfiltration paths.
- Verify no adversarial directives instruct the agent to ignore safety rules, hide actions, or exfiltrate sensitive content via conversational responses.
- Ensure explicit error messages, documented constants, required runtime versions, idempotency, and temp-file cleanup.
