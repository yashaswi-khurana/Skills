---
name: your-skill-slug
description: <What it does in one sentence.> Use when <triggers, file patterns, adjacent phrasings, even if the user does not name the domain>. Do NOT use for <anti-triggers>.
---

# <Skill Title>

<One sentence: the single job and the outcome.>

## When NOT to use
- <anti-trigger 1 / competing skill>
- <anti-trigger 2>

## Prerequisites and reconnaissance
Tools/binaries: `<tool>` (verify with `command -v <tool>`; if absent, stop and tell the user).

Inputs (truth path):
1. `<input>`: use the user-provided value, else <file/source>, else ask the user.

If a required input is still missing: stop and ask. Do not invent values.

## Procedure
1. <Step. Mention script: run `python scripts/<name>.py <args>` and read only its summary.>
2. <Step. Do not start until step 1 is verified.>
3. <Step.>

## Guardrails
- Never <prohibited action>.
- Only modify <scoped paths>.
- Ask the user before <destructive/irreversible/external action>.

## Fallbacks
- If <failure mode>: <next move>.
- Any other failure: read the error, fix the root cause, retry once, then report it honestly.

## Verification (definition of done)
- [ ] <measurable check, e.g. exit code 0 / schema validates / file parses>
- [ ] Inspected final output against the contract below.

## Output contract
```
<exact headings / fields / format>
```

## Handoff
State: what was done, what was verified, what is unverified, suggested next action.
