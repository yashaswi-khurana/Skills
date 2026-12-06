---
name: dual-readable-markdown-plan
description: Generates a single Markdown (.md) plan or spec with Mermaid diagrams. Make sure to use this skill whenever the user asks for an implementation plan, technical spec, design doc, RFC, PRD, migration roadmap, or structured project plan—even if they do not mention Markdown or Mermaid. Not for casual chat answers, pure code edits, or multi-file documentation sites.
license: MIT
metadata:
  author: technical-documentation-engineering
  version: "1.0.0"
---

# Dual-Readable Markdown Plan Authoring

Produce a single, self-contained `.md` file that humans scan in seconds, LLMs parse deterministically, and CommonMark/GFM plus Mermaid renderers compile without syntax errors.

## Step 1: Classify Complexity Before Writing

Classify the request into one of three tiers before drafting. Scaling structure to task size prevents the 2–3x token bloat and human reviewer fatigue caused by applying enterprise templates to small tasks.

- **Tier 1 (Simple):** Touches 1–2 files or components, has ≤5 sequential tasks, one owner, and no branching or concurrency. Target 150–400 words. Include only: YAML frontmatter, `# H1` title, `>` TL;DR blockquote, Context and goal, Scope and non-goals, Actionable task checklist, and Verification criteria. Emit **0 Mermaid diagrams** because linear lists communicate simple sequences faster and carry zero parser risk.
- **Tier 2 (Medium):** Touches 3–10 files or components, has 6–12 tasks, or involves 2–3 services/actors or ≥2 decision branches. Target 400–1,200 words. Add: Normative conventions (if using BCP 14), Assumptions and constraints, Approach and trade-offs, Alternatives considered table, Milestone/dependency table, Top risks, and Open questions. Emit **1 targeted Mermaid diagram** if a complexity threshold in Step 4 triggers.
- **Tier 3 (Complex Multi-Phase):** Spans multiple phases or teams, >3 services/systems, >12 tasks, stateful lifecycles, or critical-path schedules. Target 1,200–3,000 words. Use the full Golden Template, including Cross-cutting concerns (security, observability, rollback), Decisions log (`DEC-`), and an `## Optional` appendix. Emit **2–4 modular Mermaid diagrams** (each ≤15 nodes) separated by architectural or temporal view.

If critical scope or constraints are ambiguous, ask at most 2–3 high-leverage clarifying questions—or state explicit, numbered assumptions (`A-01`) upfront so the user can correct them rapidly instead of blocking delivery.

## Step 2: Structure for Dual (Human + LLM) Comprehension

Follow an inverted-pyramid funnel so readers who stop after the first screen still capture the core decision, while downstream coding agents get unambiguous execution contracts.

1. **Open with YAML frontmatter and one `# H1` title:** Include `id`, `title`, `status` (`DRAFT`, `IN_REVIEW`, `APPROVED`, `IN_PROGRESS`, `BLOCKED`, `DONE`), `tier`, `owner`, and ISO dates (`YYYY-MM-DD`). Place `# H1` immediately after frontmatter with no second H1 anywhere in the file, because strict parsers (`MD025`/`MD041`) and document indexers treat H1 as the unique document identity.
2. **Place a `>` TL;DR blockquote directly under `# H1`:** Summarize the problem, chosen approach, and measurable outcome in 2–3 sentences. Adopting this `llms.txt` convention lets both human executives and context-constrained agents ingest the document's purpose in one glance.
3. **Present Context before Proposal:** Describe baseline facts, metrics, and pain points before proposing a solution. Presenting the proposal first biases reviewers toward critiquing implementation details before agreeing that the problem is framed correctly.
4. **Make Goals binary-checkable and Non-Goals realistic:** Express every goal (`REQ-01`) with a measurable yes/no threshold (e.g., `"p99 latency < 500 ms"` rather than `"faster checkout"`). List only non-goals that a reasonable stakeholder might otherwise assume are in scope; obvious exclusions waste tokens.
5. **Apply BCP 14 (RFC 2119 + RFC 8174) strictly in ALL CAPS:** When stating normative requirements, include the one-line BCP 14 notice and use only uppercase `MUST`, `MUST NOT`, `SHOULD`, `SHOULD NOT`, and `MAY`. Keeping requirement keywords strictly uppercase prevents ordinary lowercase English words ("should", "may") from creating accidental hard constraints.
6. **Make execution machine-actionable:** Assign immutable, regex-parseable IDs (`REQ-01`, `M1`, `T-1.1`, `R-01`, `DEC-01`, `OQ-01`), pair GFM checklists (`- [ ]`) with an explicit `Depends On` column so agents can compute execution order topologically, and write acceptance criteria in EARS notation (`WHEN <condition>, THE SYSTEM SHALL <observable behavior>`) or exact CLI verification commands.
7. **Separate Reference from Explanation by section:** Keep task tables, schemas, and checklists austere and scannable; place rationale and trade-off discussions in dedicated Approach and Alternatives sections so neither form dilutes the other.
8. **Place secondary material under `## Optional`:** Put glossaries, background links, and deep reference notes in a final `## Optional` section (`llms.txt` convention) so downstream agents know they can trim it first under tight token budgets.
9. **Omit copy-pasted source dumps:** Describe contracts, invariants, and interfaces concisely instead of pasting long code blocks that inflate token cost and rot quickly.

## Step 3: Enforce CommonMark, GFM, and Readability Hygiene

Strict syntactic compliance prevents silent rendering glitches across GitHub, GitLab, VS Code, Obsidian, and automated Markdown AST parsers.

- **Increment headings sequentially (`MD001`, `MD024`, `MD026`):** Move strictly `H1 -> H2 -> H3` in sentence case, keep every heading unique for stable anchor links, and omit trailing colons or periods.
- **Pad all block elements (`MD022`, `MD031`, `MD032`, `MD058`):** Surround every heading, list, table, and fenced code block with exactly one blank line, and never emit consecutive blank lines. Adjacent block elements without blank lines merge unpredictably in strict CommonMark parsers.
- **Write pure Markdown (`MD010`, `MD033`, `MD047`):** Use 2-space indentation (zero hard tabs), avoid raw inline HTML so non-HTML renderers parse cleanly, use `-` consistently for unordered lists, and end the file with a single trailing newline.
- **Label every code fence (`MD040`) and prevent fence collisions:** Specify a language tag (`mermaid`, `bash`, `yaml`, `text`) on every opening fence. Output the deliverable directly as raw Markdown rather than wrapping the entire document in triple backticks; if you must embed a Markdown snippet containing triple-backtick fences, make the outer fence strictly longer (` ```` `) because same-length nested fences cause high-rate parser breakages.
- **Keep GFM tables compact and valid:** Always include leading and trailing pipes (`|`), escape literal pipes (`\|`), keep rows ≤150 characters wide, and never put nested lists or multi-paragraph text inside table cells—use subsections when rows grow complex.
- **Write for rapid human scanning:** Use active voice, second person (`"you"`) for instructions, conditions before actions (`"If validation fails, revert..."`), one idea per short paragraph, descriptive link text (no bare URLs or `"click here"`), and ISO dates (`YYYY-MM-DD`).

## Step 4: Apply Mermaid Decision Thresholds and Render-Safe Syntax

Include a Mermaid diagram **only** when the plan crosses at least one testable threshold below. Diagrams on trivial linear flows add clutter and maintenance cost without clarifying structure.

| Trigger Threshold | Diagram Type | Why This Type Fits |
| :--- | :--- | :--- |
| ≥2 conditional branches, retries, or error loops | `flowchart TD` (or `LR` for ≤6 stages) | Makes branching logic and termination paths immediately scannable. |
| ≥3 actors/services exchanging ≥4 ordered messages | `sequenceDiagram` | Preserves chronological call/response order and failure branches. |
| ≥3 phases or ≥6 tasks with parallel tracks / `after` deps | `gantt` | Exposes critical path, parallelism, and milestone gates. |
| ≥4 lifecycle states with guarded transitions or rollback | `stateDiagram-v2` | Prevents illegal state transitions and highlights recovery paths. |
| ≥3 data entities with explicit cardinality (`1:N`, `M:N`) | `erDiagram` | Documents relational invariants and key ownership compactly. |
| ≥4 deployable containers crossing trust/team boundaries | `flowchart LR` + `subgraph` | Delivers C4 Container clarity using universally supported syntax. |
| ≥3 interacting interfaces/classes | `classDiagram` | Clarifies inheritance and dependency direction cleanly. |
| Multi-stage user journey with friction scoring | `journey` | Surfaces UX pain points across actors and stages. |
| Concurrent release and development branches | `gitGraph` | Visualizes branch and commit topology unambiguously. |

### Render-Safe Mermaid Rules (Why Each Matters)

1. **Stick to the portable core subset:** Use only the core diagram types above. Avoid `-beta` diagrams (`architecture-beta`, `usecase-beta`), experimental `C4Context`, and v11+ JSON node shapes (`@{ shape: ... }`) because platforms ship different Mermaid versions (v10–v12+). If the user explicitly targets Azure DevOps Wiki, substitute `graph` for `flowchart` because Azure DevOps rejects the `flowchart` keyword.
2. **Start line 1 with the diagram declaration:** Place zero prose or nested backticks inside the ` ```mermaid ` fence; Mermaid selects its parser from the first non-frontmatter token.
3. **Never use reserved words as bare node IDs:** Avoid lowercase `end`, `class`, `style`, `graph`, `subgraph`, `click`, and `direction` as node identifiers—lowercase `end` prematurely terminates `subgraph`/`alt`/`loop` blocks. Always use short safe IDs and quoted display text (e.g., `finish["End"]`).
4. **Always quote labels with punctuation and keep spaces around arrows:** Wrap flowchart node and edge labels containing `()`, `[]`, `|`, `:`, commas, or `==` in straight ASCII double quotes (`parse["Parse (JSON)"]`, `-->|"Yes (valid)"|`) so the lexer never misreads punctuation as shape or edge syntax. Always put spaces around connectors (`dev --- ops`) because `---o` and `---x` parse as circle/cross arrowheads, and keep `&` inside quotes so it does not split nodes.
5. **Escape quotes properly and avoid literal `\n` and `;`:** Never use curly quotes (`“ ”`). Escape literal double quotes inside labels with `#quot;`. Never place raw semicolons `;` in sequence messages or unquoted labels (Mermaid parses `;` as a statement terminator). Keep labels on one line; if wrapping is necessary, use `<br/>` rather than literal `\n`, which prints verbatim.
6. **Keep `%%` comments free of `{}`:** Curly braces inside comments resemble deprecated `%%{init}%%` directives and break parsing.
7. **Close every block and balance activations:** Match every `subgraph`, `alt`, `opt`, `loop`, `par`, `critical`, `break`, and `box` with an explicit `end`. In `sequenceDiagram`, ensure every `activate` has a matching `deactivate` on every execution branch. In `erDiagram`, always append `: label` to every relationship. In `stateDiagram-v2`, never connect internal states across two different composite states.
8. **Omit custom theme blocks by default:** Skipping hardcoded colors lets GitHub, VS Code, and Obsidian automatically adapt diagrams to light and dark modes. If custom `classDef` styling is essential, maintain WCAG 2.2 AA contrast (≥4.5:1 text, ≥3:1 strokes) and never encode meaning by color alone.
9. **Cap cognitive load at ≤15 nodes:** Split diagrams exceeding 15 nodes vertically by abstraction level (System Context -> Container -> Component) or horizontally by lifecycle phase to prevent label overlap. Label every arrow as a clear one-way action or protocol.
10. **Include accessibility metadata and a text-only fallback:** Place `accTitle:` (single line) and `accDescr:` (single line or `{ ... }` block) immediately below the diagram declaration so Mermaid emits screen-reader SVG ARIA tags. Immediately follow every diagram with a concise prose/table summary—and a 1–2 line legend if shapes or dashed edges carry distinct meanings, since Mermaid lacks a native legend—so text-only AI agents and non-rendering tools (Slack, Confluence) lose zero information.

## Step 5: Validate Before Delivery

Never rely solely on visual inspection for parser compliance.

1. **Run automated checks when shell tools exist:** Execute `scripts/validate_plan.py <output.md>` (or run `markdownlint-cli2 <output.md>` plus `npx --yes @sysid/mmdlint <output.md>`). Prefer headless `mermaid.parse` (`mmdlint`) over `mmdc` in sandboxes because `mmdc` requires Chromium/Puppeteer. Fix every reported error and re-run until exit code is `0`.
2. **Run a manual line-by-line audit when shell tools are unavailable:** Verify all 22 binary checks in `references/checklist.md` (covering frontmatter, single H1, blank-line padding, language tags, fence lengths, BCP 14 capitalization, dangling task IDs, Mermaid node count ≤15, safe IDs, quoted punctuation, balanced blocks, `accTitle`/`accDescr`, and text fallbacks).
3. **Deliver only the finished Markdown artifact** (or save it to the requested `.md` path and report validation status concisely).

## Bundled Resources (Load Only When Needed)

- Read `references/golden-template.md` when drafting a Tier 2 or Tier 3 plan and you need the full section skeleton.
- Read `references/mermaid-cheatsheet.md` when verifying syntax edge cases for `gantt`, `erDiagram`, `stateDiagram-v2`, or `classDiagram`.
- Read `references/checklist.md` to execute the 22-point pre-delivery audit.
- Execute `scripts/validate_plan.py <path/to/plan.md>` to deterministically lint Markdown and parse-check all Mermaid blocks without a browser.
