# Pre-Delivery Self-Check Checklist

Run every item below as a strict binary **PASS / FAIL** gate before delivering the `.md` file.

- [ ] **1. Single-file purity:** Emitted as a single standalone `.md` file without an extraneous outer triple-backtick wrapper (or with a strictly longer fence if quoted).
- [ ] **2. Valid frontmatter & single H1:** YAML frontmatter (if included) is valid, and exactly one `# H1` appears immediately after it.
- [ ] **3. Inverted-pyramid TL;DR:** A `>` blockquote summary appears directly beneath `# H1`.
- [ ] **4. Strict heading hierarchy:** Heading levels never skip (`H1 -> H2 -> H3`), use sentence case, and omit trailing punctuation.
- [ ] **5. Block whitespace hygiene:** Exactly one blank line surrounds headings, lists, tables, and fenced code blocks, with zero consecutive blank lines.
- [ ] **6. Pure CommonMark/GFM:** Zero hard tabs, zero raw inline HTML (outside allowed Mermaid `<br/>` if needed), and a single trailing newline at EOF.
- [ ] **7. Fenced code language tags:** Every code fence specifies a language (`mermaid`, `bash`, `yaml`, `text`).
- [ ] **8. Link & table hygiene:** Zero bare URLs or empty links; descriptive link text; GFM tables have balanced pipes and compact rows (`<=150` chars).
- [ ] **9. BCP 14 requirement clarity:** Uppercase `MUST`/`MUST NOT`/`SHOULD`/`SHOULD NOT`/`MAY` are paired with the BCP 14 notice, and lowercase prose avoids ambiguity.
- [ ] **10. Context before proposal:** Background facts and baseline metrics precede the proposed solution.
- [ ] **11. Checkable goals & realistic non-goals:** Every goal has a binary-testable metric/condition; non-goals exclude plausible out-of-scope items.
- [ ] **12. Tier-appropriate length & sections:** Matches Tier 1/2/3 scope without filler or code dumps.
- [ ] **13. Machine-actionable IDs & dependencies:** Uses consistent IDs (`REQ-`, `T-`, `R-`, `DEC-`), status enums, and valid `Depends On` references.
- [ ] **14. Verifiable acceptance criteria:** Core requirements map to EARS criteria (`WHEN ..., THE SYSTEM SHALL ...`) or executable checks.
- [ ] **15. Diagram threshold justified:** Diagrams appear only when complexity thresholds trigger (`0` for Tier 1, `1` for Tier 2, `2–4` for Tier 3).
- [ ] **16. Diagram cognitive-load cap:** Each Mermaid diagram has `<=15` nodes and labeled one-way edges.
- [ ] **17. Mermaid header & safe keywords:** Line 1 of each Mermaid block starts with a core diagram type; no `-beta` types or hardcoded themes.
- [ ] **18. Mermaid safe IDs & spacing:** No lowercase `end`/`class`/`style`/`graph`/`subgraph` IDs; spaces around connectors.
- [ ] **19. Mermaid label quoting & escaping:** Labels with punctuation use straight ASCII `"` quotes, `#quot;` for inner quotes, no raw `;` in sequence messages, no curly quotes, no literal `\n`.
- [ ] **20. Balanced blocks & comments:** All blocks and `activate`/`deactivate` pairs are balanced; no `{}` inside `%%` comments.
- [ ] **21. Accessibility & text fallback:** Diagrams include `accTitle:`/`accDescr:` (where applicable) plus a prose/table fallback and legend when needed.
- [ ] **22. Parser verification:** Ran `markdownlint-cli2` and `mmdlint` / `mermaid.parse` (exit code `0`) when available, or manually audited every line otherwise.
