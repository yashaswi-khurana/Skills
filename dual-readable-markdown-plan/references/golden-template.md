# Golden Plan Template

Scale this skeleton by tier: **Tier 1 (Simple)** keeps Frontmatter, H1 + TL;DR, Context & Goals, Scope/Non-Goals, Execution Checklist, and Acceptance Criteria; **Tier 2 (Medium)** adds Normative Conventions, Assumptions/Constraints, Approach + 1 Diagram, Alternatives, Dependencies, Top Risks, and Open Questions; **Tier 3 (Complex Multi-Phase)** uses the full skeleton below.

```markdown
---
id: "<kebab-case-plan-id>"
title: "<Concise Sentence-Case Plan Title>"
status: "DRAFT" # DRAFT | IN_REVIEW | APPROVED | IN_PROGRESS | BLOCKED | DONE | DEPRECATED
tier: "tier-3-complex" # tier-1-simple | tier-2-medium | tier-3-complex
owner: "<Name or Team>"
created: "YYYY-MM-DD"
updated: "YYYY-MM-DD"
---

# <Concise Sentence-Case Plan Title>

> **TL;DR:** <2–3 sentence inverted-pyramid summary stating the problem, chosen approach, primary measurable outcome, and target milestone or horizon.>

## Normative conventions

The key words `MUST`, `MUST NOT`, `SHOULD`, `SHOULD NOT`, and `MAY` in this document are to be interpreted as described in BCP 14 (RFC 2119 and RFC 8174) when, and only when, they appear in all capitals.

## Context and problem statement

<Objective facts only—current baseline metrics, pain points, and who is affected. Do not disguise the proposed solution as context.>

## Goals and non-goals

### Goals

- **REQ-01:** <Binary yes/no checkable goal with explicit metric and target threshold.>
- **REQ-02:** <Binary yes/no checkable goal with explicit metric and target threshold.>

### Non-goals

- <Explicitly excluded item that a reasonable stakeholder might otherwise assume is in scope, plus brief rationale.>

## Assumptions and constraints

- **Assumption A-01:** <Fact treated as true; note impact if invalidated.>
- **Constraint C-01:** <Non-negotiable technical, security, budget, or timeline boundary using BCP 14 language.>

## Approach and architecture

<High-level summary of the chosen design and key trade-offs before diving into specifics.>

```mermaid
flowchart LR
  accTitle: <Short Accessible Title>
  accDescr: <1-2 sentence plain-English summary of nodes and relationships>
  src["<Source Component>"] -->|"Protocol / Action"| dst["<Target Component>"]
```

*Diagram legend and text summary:* <Plain-text summary of the flow/relationships shown above, plus shape/line conventions if non-standard, so non-rendering tools and text-only readers lose zero information.>

## Alternatives considered

| Option | Summary | Key Trade-off | Verdict |
| :--- | :--- | :--- | :--- |
| Option A (Chosen) | <Brief description> | <Primary cost or limitation> | Selected |
| Option B | <Brief description> | <Why it fails goals/constraints> | Rejected |

## Execution plan and milestones

### Milestone summary

| Milestone | Target Date | Exit Criteria | Owner | Status |
| :--- | :--- | :--- | :--- | :--- |
| **M1:** <Name> | YYYY-MM-DD | <Verifiable gate> | <Owner> | `NOT_STARTED` |
| **M2:** <Name> | YYYY-MM-DD | <Verifiable gate> | <Owner> | `NOT_STARTED` |

### Actionable task breakdown

| Task ID | Phase | Task Description | Owner | Depends On | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `T-1.1` | M1 | <Imperative, atomic deliverable> | <Owner> | None | `TODO` |
| `T-1.2` | M1 | <Imperative, atomic deliverable> | <Owner> | `T-1.1` | `TODO` |
| `T-2.1` | M2 | <Imperative, atomic deliverable> | <Owner> | `T-1.2` | `TODO` |

### Execution checklist

- [ ] `T-1.1` — <Short description> (Verify: `<command or observable check>`)
- [ ] `T-1.2` — <Short description> (Verify: `<command or observable check>`)
- [ ] `T-2.1` — <Short description> (Verify: `<command or observable check>`)

## Verification and acceptance criteria

- **AC-01 (maps to REQ-01):** WHEN `<trigger/condition>`, THE SYSTEM SHALL `<observable, measurable behavior>`.
- **AC-02 (maps to REQ-02):** WHEN `<error/edge condition>`, THE SYSTEM SHALL `<safe fallback or error response>`.

## Risks, mitigations, and rollback

| Risk ID | Risk Description | Likelihood / Impact | Mitigation | Rollback Trigger & Action |
| :--- | :--- | :--- | :--- | :--- |
| `R-01` | <Concrete failure mode> | Med / High | <Preventive control> | <Threshold -> exact revert step> |

## Decisions log

| Decision ID | Date | Decision | Rationale | Reassessment Trigger |
| :--- | :--- | :--- | :--- | :--- |
| `DEC-01` | YYYY-MM-DD | <Chosen path> | <Why chosen over alternatives> | <Condition that invalidates decision> |

## Open questions

| Question ID | Question | Owner | Target Date | Status |
| :--- | :--- | :--- | :--- | :--- |
| `OQ-01` | <Unresolved ambiguity blocking M2> | <Owner> | YYYY-MM-DD | `OPEN` |

## Optional

- **Glossary:** `<Term>` — <Exact definition used consistently throughout this plan.>
- **References:** [<Descriptive Document Title>](https://example.com/spec) — <One-line relevance note.>
```
