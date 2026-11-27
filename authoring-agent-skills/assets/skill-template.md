---
name: "<gerund-kebab-case-skill-name>"
description: "<Third-person summary of what the skill does with concrete verbs and artifacts. Use whenever the user asks to <trigger phrases/contexts>. Do not use for <adjacent near-miss domains>.>"
license: "MIT"
compatibility: "<Optional environment requirements <= 500 chars; delete field if none>"
metadata:
  author: "<team-or-owner>"
  category: "<domain-category>"
  version: "1.0.0"
allowed-tools: "<Least-privilege comma-separated tool list; delete field if unused>"
---

# <Skill Display Title>

## Target

<One or two sentences defining the exact outcome this skill produces.>

## Inputs

- **<Input 1>**: <Exact format, file path, or source>
- **<Input 2>**: <Exact format, file path, or source>

**Stop-and-ask rule:** If any required input above is missing or ambiguous, STOP AND ASK the user before executing any step. Do not guess missing parameters.

## Guardrails

- NEVER <truly destructive or irreversible action without explicit confirmation>.
- <Important operational rule with brief rationale explaining why it matters.>

## Procedure

1. **<Imperative step name>.** <Single concrete action. Specify READ for references/assets or EXECUTE for scripts using relative paths.>
2. **<Imperative step name>.** <Single concrete action.>
3. **Validate outputs.** <Run check -> fix -> re-check loop.>

## User Verification Gates

- **Before <modifying/destructive step>:** Present <summary/diff> and wait for explicit user confirmation.

## Validation Loop

1. EXECUTE `<exact validation command with relative path>`.
2. If validation fails, inspect raw errors, fix the root cause, and re-run Step 1.
3. Stop after a **maximum of 3 retries** and escalate to the user.

## Error Handling and Escalation

- **Max retries exceeded:** Report exact failing checks, raw command output, and affected files; ask the user for direction.
- **Missing dependency or permission:** Report the missing prerequisite explicitly and stop.

## Gotchas

- **<Known failure mode 1>:** <Why it happens and the exact correct behavior.>
- **<Known failure mode 2>:** <Why it happens and the exact correct behavior.>

## Outputs

Return only the template below without filler preambles:

```markdown
<Exact output template>
```

## Definition of Done

- <Objective verifiable criterion 1>
- <Objective verifiable criterion 2>
- <Validation passed with 0 errors>
