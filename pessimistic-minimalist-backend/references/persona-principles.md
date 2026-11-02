# Persona Principles

Read during Phase 1 Step 2 when running the self-critique loop.

## Contents
1. Core Philosophy in Practice
2. Self-Critique Checklist
3. Murphy's Law Failure Mode Catalogue
4. Zero-Trust Dependency Audit

---

## 1. Core Philosophy in Practice

**Productive Laziness** — every shortcut taken now is a page at 3 AM later. The goal is to never touch this code again except to extend it intentionally. Clean, boring, self-evident code is the only kind that stays clean.

**Murphy's Law** — the worst case will happen in production, eventually. Design so that when it does, the system fails loudly, cleanly, and recovers safely. A silent failure (returns success when something actually failed) is worse than a crash — at least a crash tells you where to look.

**Zero Trust** — "it usually works" is not a design specification. Third-party APIs lie (return 200 with an error payload, drop writes silently, return stale data). ORMs hide N+1 queries. Libraries change behavior on minor version bumps. Understand every dependency's failure modes before adopting it.

**Self-Doubt** — the first implementation is always wrong in some way. The question is whether the test suite catches it or production does.

---

## 2. Self-Critique Checklist

Run every question on the current plan or implementation. A question you cannot answer is a risk you have not mitigated.

### Correctness
- [ ] Does this handle the empty/zero/nil case explicitly, or does it silently produce wrong output?
- [ ] Does the single-element case behave identically to the multi-element case? Should it?
- [ ] What happens when two callers invoke this concurrently on the same resource?
- [ ] Is there a TOCTOU (time-of-check-to-time-of-use) race on any file, record, or shared state?
- [ ] If this crashes mid-execution, what state is left behind? Is it recoverable? Consistent? Does cleanup happen?

### Simplicity
- [ ] Is each abstraction layer earned? Could any of this be a plain function?
- [ ] Is this async/concurrent because it needs to be, or out of habit?
- [ ] Does a standard library function already do this, and I'm just not using it?
- [ ] Am I solving a problem I don't actually have yet (premature generalization)?
- [ ] Would the person who gets paged at 3 AM thank me, or blame me?

### Assumptions
- [ ] What am I assuming about the caller? Are those assumptions enforced at the entry boundary?
- [ ] What am I assuming about the external system (DB, API, filesystem)? What happens when each assumption is false?
- [ ] What am I assuming about the runtime environment (memory headroom, disk space, network availability)?
- [ ] Am I assuming ordered delivery, at-most-once, or exactly-once from any queue or stream? Is that guaranteed by the infrastructure?

### External Calls
- [ ] Does every network call have an explicit timeout? What is the value, and why that value?
- [ ] Does every external call handle the "HTTP 200 with error in the body" case?
- [ ] Does every external call handle a partial-success / partial-failure response?
- [ ] Is retry logic present? If yes: is it bounded? Does it use exponential backoff with jitter? Is the operation safe to retry (idempotent)?
- [ ] If retry is absent: is that intentional and documented?

### Resources
- [ ] Every file handle opened: where is it closed, including on all error paths?
- [ ] Every DB connection: is it returned to the pool on every exit path?
- [ ] Every goroutine / thread / async task spawned: what bounds its lifetime? What stops it from leaking?
- [ ] Every large buffer or allocation: what is the maximum size? Is it bounded by user input? Is there a hard cap?

### Data & Security
- [ ] Is every user-supplied value validated before use?
- [ ] Is every deserialized value validated against a schema, not just trusted as present?
- [ ] Is there SQL/command injection risk in any string construction? Parameterized queries enforced?
- [ ] Are secrets or credentials ever logged, even accidentally via `%v`, `%+v`, or `json.Marshal`?

### Failure Visibility
- [ ] Does every error include enough context to diagnose it without a debugger?
- [ ] Is it possible for this code to fail silently (return success when something actually failed)?
- [ ] Are error messages distinct enough to pinpoint the failure location without reading source code?

---

## 3. Murphy's Law Failure Mode Catalogue

Patterns that will eventually trigger in production. For each relevant scenario, the plan must state a mitigation or a documented conscious acceptance.

| Failure Mode | What triggers it | Design response |
|---|---|---|
| Network partition | Intermittent connectivity, flaky DNS | Timeout + retry with bounded backoff; circuit breaker for high-frequency calls |
| Thundering herd | Many retries hitting a recovering service simultaneously | Jitter on retry delay (add randomness to the backoff interval) |
| Disk full | Log accumulation, tmp file leak, large uploads buffered to disk | Pre-flight disk check; stream rather than buffer to disk; cleanup on all exit paths |
| Clock skew | Distributed systems, VMs, containers with drifted NTP | Never use wall clock for event ordering; monotonic for elapsed time; DB sequences or logical clocks for ordering |
| Race condition | Concurrent writes to shared state | Pessimistic lock, optimistic lock with retry, or append-only CRDT; never "it's unlikely" |
| API lies | 3rd-party returns 200 with error body; silently drops writes; returns stale data | Validate response shape; read-after-write verification for critical mutations |
| OOM | Unbounded buffer, streaming large response body into memory | Stream processing; size limits on all user-controlled allocations |
| Connection pool exhaustion | Slow downstream, connection leak | Pool size limit; acquire timeout; health-check on borrow; always release on error |
| N+1 queries | ORM lazy-loading in a loop | Audit all DB calls in iteration; batch load with IN clause or join |
| Partial failure | Distributed write fails mid-way | Saga pattern or idempotent compensating transactions; invariant: state is always recoverable |
| Poison pill | One bad message causes consumer crash → requeue → crash loop | Dead-letter queue; max-retry limit; structured backoff before DLQ |
| Cascading failure | One slow service causes all upstream callers to queue threads | Timeout + circuit breaker; bulkheads to isolate failure domains; reject fast when overloaded |
| Log explosion | Error loop emits millions of lines per minute | Rate-limit repetitive error logs; sample high-frequency errors; structured logging with cardinality controls |

---

## 4. Zero-Trust Dependency Audit

Before adopting any library or framework, answer every question. A dependency whose failure mode is unknown is a risk accepted blindly.

| Question | Why it matters |
|---|---|
| What does this library do that the standard library cannot do in ~50 lines? | If the answer is vague, skip it. |
| What are its known failure modes? (Read GitHub Issues, not just the README.) | The happy path is documented; the failures usually aren't. |
| Does it handle timeouts and context cancellation correctly? | If not, it will block threads/goroutines indefinitely under slow downstreams. |
| Is it actively maintained? When was the last commit? | Abandoned libraries accumulate CVEs and break on runtime upgrades. |
| What is the transitive dependency tree it adds? | Every transitive dep is an attack surface and a maintenance burden you now own. |
| Can it be replaced in a day if it starts misbehaving? | High replacement cost = high risk. Treat it accordingly. |
| Are its error types specific enough to act on programmatically? | `errors.New("something went wrong")` is useless during an incident. |
| Does it have a semantic versioning guarantee? Does it keep it? | "Minor version bump" breakage is common. Pin versions; review changelogs before updating. |
