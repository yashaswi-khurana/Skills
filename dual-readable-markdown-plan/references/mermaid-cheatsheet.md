# Mermaid Cheatsheet and Failure Prevention

## Portable Diagram Patterns

- **Decision/retry logic (`>=2` branches):** `flowchart TD` (or `LR` for `<=6` stages), quoting labels that contain punctuation (`()`, `[]`, `|`, `:`, `,`, `==`).
- **Multi-actor calls (`>=3` actors, `>=4` ordered messages):** `sequenceDiagram` with balanced `activate`/`deactivate` and `alt`/`else`/`end` blocks, avoiding semicolons `;` in messages.
- **Phased schedules (`>=3` phases or `>=6` tasks with dependencies):** `gantt` with `dateFormat YYYY-MM-DD` and optional tags (`done`, `active`, `crit`, `milestone`) placed before IDs and dates.
- **Lifecycles (`>=4` states):** `stateDiagram-v2` without cross-composite internal transitions.
- **Data models (`>=3` entities):** `erDiagram` with explicit cardinality and `: label` on every relationship.
- **Container boundaries (`>=4` containers):** `flowchart LR` with `subgraph` blocks (portable alternative to experimental `C4Context`).

## Top Failure Modes and Fixes

1. **Nested fence collision:** Do not wrap a full Markdown deliverable in triple backticks; if quoting Markdown containing inner fences, use a strictly longer outer fence (` ```` `).
2. **Unquoted punctuation in labels:** Wrap labels containing `()`, `[]`, `|`, `:`, or commas in straight ASCII `"` quotes.
3. **Reserved word node IDs:** Never use lowercase `end`, `class`, `style`, `graph`, or `subgraph` as node IDs; use safe IDs like `finish["End"]`.
4. **Edge operator collisions:** Pad arrows with spaces (`dev --- ops`) so `---o` or `---x` does not trigger unintended markers, and keep `&` inside quotes.
5. **Unbalanced blocks or activations:** Pair every `subgraph`, `alt`, `opt`, `loop`, `par`, and `activate` with its matching closing keyword.
6. **Literal `\n` or `{}` in comments:** Avoid literal `\n` in plain strings (use `<br/>` if wrapping) and avoid `{}` inside `%%` comments.
