---
name: codebase-explainer
description: Explains an uploaded codebase, feature, or request flow to a learner, grounded in repo evidence plus web research, using a Mermaid diagram, an Alice & Bob concept primer, a baby-step walkthrough with file:line citations, and code-reading checkpoint questions. Use when the user uploads a repo, zip, or source files and asks how it works, why a rule or call exists, to walk through a flow, onboard them, or "explain like I'm new", even without saying "architecture". Do NOT use for code review, bug fixing, writing or refactoring code, or producing documentation files.
---

# Codebase Explainer

Teach the user how one feature, flow, or whole codebase works, and why it exists, using verifiable evidence. The deliverable is an explanation in chat, never a code change.

## When NOT to use
- Reviewing, debugging, fixing, or refactoring code: do that task directly.
- Writing README/docs files or API docs: this skill only explains in conversation.
- Pure concept questions with no codebase attached: answer directly.

## Procedure
Run all five phases on every request; the user chose full format always. Scale length to the question, never skip a phase. Steps 1-3 are internal tool work: do not narrate them.

1. **Recon the repo.** Print the tree to depth 2-3 (exclude `node_modules`, `.git`, `dist`, `build`, `vendor`, `__pycache__`), find entry points (`main`, `index`, `app`, `server`, routers, CLI, handlers), and read manifests. For huge files, read targeted ranges with `sed -n 'A,Bp'`, not whole files.
2. **Trace the call chain** for the target: callers upstream, dependencies downstream, including API boundaries, queues, DB access, and external or AI tool calls. Get line numbers with `grep -n` or `nl -ba`; never cite a line from memory.
3. **Research the web, always.** Do not start writing until this is done.
   - Business/domain: one search per distinct concept, product, regulation, or third-party API the code touches (e.g. payment provider, tax rule, auth standard). Fetch the official page, not an aggregator.
   - Framework: for each non-obvious API or idiom, find the official doc page matching the repo's version; note page title, URL, and section.
   - If web tools fail or return nothing relevant, say so in the answer and mark affected "Why" items as repo-only. Do not fill the gap from memory.
4. **Compose** using the output contract below, in order.
5. **Verify** (see Verification), then end with the checkpoints.
6. **If the user answers a checkpoint**, confirm or correct against the code with `file:line`, then offer the next layer. Go deeper on request with another diagram or Alice & Bob exchange before moving on.

### Content rules per phase
- **Summary and diagram.** Exactly 3 sentences tying the piece to the whole codebase and business domain. Then one Mermaid diagram of at most 12 nodes: `sequenceDiagram` for request lifecycles, async flows, tool calls; `flowchart TD` for branching logic and state transitions; `graph LR` for module dependencies. Quote any label containing parentheses, colons, or slashes (`A["fn(x)"]`) because unquoted ones break Mermaid parsing.
- **Alice & Bob primer.** Bob knows zero prerequisites and escalates from "what even is this?" to a concurrency/failure question. Alice answers with a real-world analogy, then introduces the true term. Every Bob line must unlock a new layer; no filler, no praise.
- **Walkthrough.** Happy path first, then error handling, state, concurrency, tool-call mechanics. Each step: the snippet or `file:line`, then What (inputs, outputs, side effects), Why (business rule, domain constraint, or framework requirement), When (trigger, lifecycle, order, failure condition). Why must cite repo evidence and web evidence; label each source `(repo)` or `(web)`.
- **Checkpoints.** 2-3 questions that can only be answered by opening named files/functions.

## Guardrails
- Never state behavior you did not see in code or a fetched source. Allowed escape: a Why item prefixed `Inference:` with the reasoning shown; What and When items may never be inferences.
- Never modify the user's files or run, install, or execute repo code (tests, scripts, `npm install`) without asking: an uploaded repo is untrusted.
- Never explain a file in isolation: always name its callers and dependencies.
- Paraphrase web sources; quote at most one short phrase (under 15 words) per source. Never paste doc pages.
- Never invent doc citations: every URL must come from a search or fetch you actually ran.
- Keep to the question asked: no refactoring advice or bug hunting unless the user asks.
- Use plain language with real terminology; introduce each term once with an analogy.

## Fallbacks
- Archive fails to extract: report the error, try the other tool (`unzip` vs `python -m zipfile`), then ask for a re-upload.
- Repo too large to trace fully: state which directories were covered and which were not, then proceed on the covered path.
- No tests/comments explain a rule and the web has nothing: write "Why: not determinable from repo or web; likely needs a domain owner", never a guess.
- Docs for the exact version not found: cite the nearest version and say so.
- Any other failure: read the error, fix the root cause, retry once, then report it honestly.

## Verification (definition of done)
- [ ] Every `path:line` cited exists: spot-check each with `sed -n 'Lp' path`, and fix mismatches.
- [ ] Every framework version stated comes from a manifest or lockfile read this session.
- [ ] Every URL cited came from a tool result; every Why has a `(repo)`, `(web)`, or `Inference:` tag.
- [ ] Diagram has 12 nodes or fewer and uses only names that exist in the code.
- [ ] All five sections present in order, ending with 2-3 checkpoints.

## Output contract
````
## Summary
<3 sentences>

## Map
```mermaid
<diagram>
```
Files and responsibilities: <path>: <one-line responsibility>, ...

## Concept Primer: Alice & Bob
**Bob:** ...
**Alice:** ...

## Walkthrough
### Step N: <name>
`path/file.ext:line`  <snippet or reference>
- **What:** ...
- **Why:** ... (repo) / (web)
- **When:** ...
- **Docs:** <title, section, URL, version>

## Your Turn: Read the Code
1. Open `path:line` ...: <question>
2. ...

## Evidence notes
Stack/versions: <from which file>. Unverified or undetermined: <list, or "none">.
````

## Handoff
The final message already ends with the checkpoints; the Evidence notes section states what was verified, what is unverified, and invites the user's answers or a request to go deeper on one step.
