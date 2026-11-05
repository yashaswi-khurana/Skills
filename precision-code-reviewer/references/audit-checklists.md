# Audit Checklists (Pass 4)

Contents: Pillar A Reliability · Pillar B Security & Authz · Pillar C Data & Wire Compatibility · Pillar D Error Handling · Falsy-value hazards · Discard-on-sight list

A checklist item is a *prompt to look*, not a finding. Nothing here may be reported without a traced path and 85%+ confidence (Pass 5).

## Pillar A: Concurrency and runtime reliability

| Look for | Rule | Trace requirement |
|---|---|---|
| HTTP/DB/RPC/subprocess call with no timeout, or `timeout=None` | CWE-400 | Show the call is on a request path or worker that can hang |
| Dereference of a value that can be null/None/undefined on a reachable path (map miss, optional field, empty query result, `find()` returning undefined) | CWE-476 | Name the input that produces the null |
| Check-then-act on shared state (`if not exists: create`), read-modify-write without lock/transaction/atomic op, unsynchronized shared collections | CWE-362 | Name two concurrent actors and the interleaving |
| Mutable default argument (`def f(x=[])`, `={}`), shared class-level mutable attribute | Ruff B006 / B008 | Show a second call observing state from the first |
| Off-by-one: `<` vs `<=`, `range(n)` vs `range(n+1)`, floor vs ceil division, 0- vs 1-based pages, slice end exclusivity | CWE-193 | Give the concrete boundary input (n=0, 1, N, N+1) and wrong output |
| Pagination: missing stable sort key, offset drift under inserts, unbounded page size from user input | CWE-770 | Show duplicate/missed row or unbounded read |
| Unclosed file/socket/cursor/lock on an error path; missing `with`/`using`/`defer`/`finally` | CWE-772 | Show the early-exit path that skips close |
| Listener, timer, goroutine, subscription, or cache entry added per call and never removed; unbounded in-memory cache/list growth | CWE-401 / CWE-770 | Show the growth per request and the absent eviction |
| N+1 query introduced inside a loop over a user-controlled collection | (perf) | Only report if loop size is unbounded or large in realistic use |
| `await` missing on a promise/coroutine; fire-and-forget whose failure is lost | (logic) | Show the caller using the un-awaited result |
| Float used for money; integer overflow on counters/IDs; time zone/DST arithmetic with naive datetimes | CWE-190 / (logic) | Give a concrete value that breaks |

## Pillar B: Security and authorization regressions

Require **source -> sink** with no sanitizer between. Check the framework: ORMs, template engines, and `httpx`/`requests` wrappers often neutralize the sink already.

| Look for | Rule | Typical sink / source |
|---|---|---|
| String-built SQL (f-string, `+`, template literal) with request-derived data | CWE-89 | Source: query/body/header/path. Sink: `execute()`, `raw()`, `$queryRawUnsafe` |
| Unescaped data into HTML/DOM: `innerHTML`, `dangerouslySetInnerHTML`, `v-html`, `|safe`, `mark_safe`, template autoescape off | CWE-79 | |
| User data in `os.system`, `subprocess(..., shell=True)`, `exec`, backticks, `child_process.exec` | CWE-78 | |
| Server fetches a user-supplied URL with no allowlist, scheme check, or internal-IP block | CWE-918 | Source: URL param/webhook. Sink: `requests.get`, `fetch`, `http.Get` |
| User-controlled path joined into file ops without normalization and base-dir check (`../`) | CWE-22 | Sink: `open`, `sendFile`, `Path.join` |
| Unsafe deserialization: `pickle.loads`, `yaml.load` (non-safe), Java `ObjectInputStream`, `eval`/`new Function` on input | CWE-502 / CWE-95 | |
| **Broken object-level authorization (BOLA/IDOR):** object fetched/mutated by ID from request with no ownership/tenant check | CWE-639 / CWE-862 | Source: path/body ID. Missing: `WHERE owner_id = session.user` |
| **Identity from the wrong place:** `user_id`, `tenant_id`, `org_id`, `role`, `is_admin` read from request body/query/header instead of session/JWT claims | CWE-639 / CWE-285 | Also mass assignment: `Model(**request.json)` accepting `role`/`is_admin` |
| New route/handler/GraphQL resolver missing the auth middleware/decorator its siblings have | CWE-862 | Compare with neighboring routes |
| Authorization check moved after the side effect, or only enforced client-side | CWE-863 | |
| CSRF protection removed or state-changing GET | CWE-352 | |
| Hardcoded credential/token/private key (known prefixes `AKIA`, `ghp_`, `sk-`, `xox`, `-----BEGIN ... PRIVATE KEY-----`, or high-entropy string assigned to `secret`/`token`/`password`/`key`) in added lines | CWE-798 | Redact in output; recommend rotation |
| Secrets, tokens, or PII written to logs/errors/analytics | CWE-532 | |
| Weak crypto (MD5/SHA1 for passwords, ECB, static IV, `random` for tokens), `verify=False`, disabled cert checks | CWE-327 / CWE-330 / CWE-295 | |
| CORS `*` with credentials; cookie missing `HttpOnly`/`Secure`/`SameSite` for session cookies | CWE-942 / CWE-1004 | |

## Pillar C: Data and wire compatibility

| Look for | Why it breaks |
|---|---|
| Field removed, renamed, or type-changed in JSON/proto/Avro/GraphQL/event payload | Old clients, queued messages, and stored blobs still use the old shape |
| New **required** request field or non-nullable response field without default | Old callers fail validation; old data cannot deserialize |
| Enum value removed/renamed; new enum value that consumers `switch` on without a default | Unknown-value crash or silent misroute |
| Proto/Thrift field number reused or changed; `reserved` ignored | Silent data corruption |
| Status code or error body shape changed (e.g. 404 -> 400, string -> object) | Callers matching on it break |
| Migration: drop/rename column or table in the same release as the code that stops using it | Old app instances still running during rollout hit missing column |
| Migration: `ADD COLUMN ... NOT NULL` without default; index created without `CONCURRENTLY` (Postgres); table rewrite on large table | Failure on existing rows or long exclusive lock |
| Migration with no down/rollback path where the repo convention requires one | Cannot revert |
| Serialization version/format change with no reader for the old format (cache entries, queue messages, files on disk) | In-flight data becomes unreadable |
| Changed default value, unit (ms -> s), timezone, rounding, or sort order of an existing field | Silent semantic break |

Always pair a wire-compat finding with the Pass-2 consumer you confirmed (file:line) or the persisted data that proves old-shape data exists.

## Pillar D: Error handling and failure semantics

| Look for | Rule |
|---|---|
| Bare `except:` / `catch (e) {}` / `catch(Exception)` that swallows or logs-and-continues where the caller needs the failure | CWE-390 / CWE-755 |
| Re-raise that drops the cause/stack (`raise Exception(str(e))`, `throw new Error(e.message)`) so a caller's type-based handler no longer matches | CWE-755 |
| Retry loop around a non-idempotent call (payment, email, insert) without an idempotency key; retries with no backoff/jitter/cap | (logic) |
| Multi-step write (DB + queue + external call) with no transaction/outbox/compensation; partial failure leaves inconsistent state | (logic) |
| Error type changed so that untouched callers' `except SpecificError` / `instanceof` checks no longer fire | (contract) |
| `finally`/cleanup that can itself throw and mask the original error | CWE-755 |
| Failure path returns success-shaped value (`return {}`, `return True`) hiding an error | CWE-253 |

## Falsy-value hazards (check on every changed condition and default)

| Pattern | Hazard | Safer form |
|---|---|---|
| JS/TS `if (!count)`, `count \|\| 10`, `value ? a : b` | `0`, `""`, `false`, `NaN` treated as missing | `count == null`, `count ?? 10`, explicit comparison |
| Python `if not x`, `x or default`, `if items:` | `0`, `""`, `[]`, `{}` treated as missing | `x is None`, `default if x is None else x` |
| Python `dict.get(k) or d` | Present-but-falsy value replaced | `d.get(k, default)` plus explicit None check |
| Go zero values in structs/JSON (`omitempty`) | `0`/`false`/`""` dropped on encode; indistinguishable from unset on decode | Pointer fields or `sql.Null*` |
| SQL `WHERE col = NULL`, `NOT IN` with a NULL in the list, `COUNT(col)` vs `COUNT(*)` | NULL semantics | `IS NULL`, `NOT EXISTS` |
| PHP `empty("0")`, `==` loose compare; JS `==` | Type coercion | Strict comparison |

## Discard on sight (Pass 5 shortcuts)

Discard without further analysis when the candidate is: a naming/format/import-order preference; a "consider adding a comment/docstring"; a "this could be a constant/enum" with no bug; speculative performance on a non-hot path; a TODO in the diff; a missing test (unless in `/test-gaps` mode); anything dependent on a deployment fact you could not verify; or a finding about code the diff did not touch and did not affect.
