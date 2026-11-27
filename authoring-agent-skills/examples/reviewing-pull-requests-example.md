# Worked Example: Authoring `reviewing-pull-requests`

## Brief Summary

- **Task:** Inspect a Git pull request diff for correctness bugs, security risks, and missing tests, outputting a severity-ranked review checklist.
- **Target platform:** `claude-code`
- **Risk level:** `read-only`
- **Scope:** `project-local` (`.claude/skills/reviewing-pull-requests/`)

## Fit-Check Verdict

PASS — Repeatable multi-step code review workflow invoked on demand with structured output; does not belong in always-on `CLAUDE.md`.

## Resulting Minimal `SKILL.md`

```markdown
---
name: reviewing-pull-requests
description: "Audits Git pull request diffs for correctness bugs, security vulnerabilities, edge cases, and test gaps, producing a severity-ranked review report. Use whenever the user asks to review a PR, inspect a branch diff before merging, or check changes for bugs. Do not use for writing new features, auto-fixing code, or configuring CI pipelines."
license: MIT
allowed-tools: Read, Glob, Grep, Bash(git diff *), Bash(git log *)
context: fork
agent: Explore
---

# Reviewing Pull Requests

## Target

Analyze a pull request diff in read-only mode and produce a concise, severity-ranked defect report grounded in exact file paths and line numbers.

## Inputs

- **Diff target**: Base branch or commit range (e.g., `origin/main...HEAD`).

**Stop-and-ask rule:** If the target branch or PR range is unspecified and cannot be determined from `git status`, STOP AND ASK the user before running diffs.

## Procedure

1. **Collect diff scope.** EXECUTE `git diff --stat <range>` and `git diff <range>`.
2. **Inspect surrounding context.** Use `Read` and `Grep` to verify callers, types, and invariants referenced by changed lines.
3. **Classify findings.** Group concrete defects into Critical, Warning, and Note; exclude style nits already enforced by formatters.
4. **Verify every citation.** Confirm every reported file path and line number exists in the diff before emitting the final report.

## Gotchas

- **Reviewing without surrounding context:** Diff hunks hide callers and error handlers; always read full modified functions before flagging a bug.
- **Noisy style feedback:** Reporting whitespace or naming nits obscures real logic bugs; focus strictly on correctness, security, and test coverage.

## Outputs

Return only the structured review below without filler preambles:

- **Verdict:** Approve | Request Changes
- **Findings:** Table of `Severity | File:Line | Issue | Suggested Fix`
- **Missing Tests:** Bulleted list of untested edge cases

## Definition of Done

- All changed files in `<range>` were inspected.
- Every finding cites an exact `file:line` and concrete failure mechanism.
- Zero files were modified.
```

## Expected Validation Output

```text
[PASS] .claude/skills/reviewing-pull-requests (platform=claude-code)
  All deterministic checks passed with 0 errors and 0 warnings.
```
