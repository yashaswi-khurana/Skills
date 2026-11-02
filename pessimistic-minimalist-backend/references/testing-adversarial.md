# Adversarial Testing Reference

Full test matrix, mock strategies, and language-specific fault injection patterns.

## Contents
1. Category Definitions & What to Assert
2. Mock & Stub Strategies
3. Language-Specific Patterns (Go, Python, Node.js/TypeScript, Java/Kotlin)
4. Concurrency Test Techniques
5. Resource Exhaustion Simulation
6. Tests That Prove Nothing — Anti-Patterns

---

## 1. Category Definitions & What to Assert

### Happy Path
The minimum viable test. Must exist. Not sufficient alone.
- Test the primary use case with valid, representative input.
- Assert on the full output shape — not just "it didn't throw".
- If the function returns data, assert on specific values, not `.toBeTruthy()` or `assert result is not None`.

### Boundary Conditions
Where bugs cluster. These must be explicit, named test cases.
- Empty collection: `[]`, `{}`, `""`
- Single-element collection: `[x]`
- Collection at the maximum expected size
- Zero numeric value: `0`, `0.0`
- Maximum numeric value (overflow boundary): `INT_MAX`, `UINT_MAX`, `math.MaxInt64`
- Negative numeric value where the domain should disallow it
- nil / null / None / undefined
- All-whitespace string: `"   "`
- String of only special characters: `"!@#$%^&*()"`
- Date/time boundaries: Unix epoch (0), year 2038, leap day (Feb 29), DST transition hour

### Malformed Inputs
Treat external input as hostile. Callers and upstreams can send anything.
- Wrong type: send a string where an integer is expected, and vice versa
- Truncated data: JSON missing a closing brace, gzip-compressed body that is not valid gzip
- Extra unexpected fields: should be either ignored or rejected — test which, and assert it
- Missing required fields: all required fields absent, and one-at-a-time missing
- Deeply nested structure: exceed stack depth assumptions (stack overflow risk)
- Very long string: DoS via memory or regex catastrophic backtracking
- Unicode edge cases: emoji (`😀`), zero-width joiners (`\u200D`), right-to-left override (`\u202E`), null byte (`\x00`), replacement character (`\uFFFD`)
- Numeric strings: `"1e308"` (overflow), `"NaN"`, `"Infinity"`, `"-0"`, `"0x1F"` (hex)

### Error Path Coverage
Every explicit error branch must be exercised. Non-negotiable.
- Inject the exact condition that triggers each `if err != nil`, `except`, `catch`, `.Err()`, `Result::Err` branch.
- Verify the error is propagated with context (not swallowed, not replaced with a generic message).
- Verify the caller receives a meaningful, actionable error type or message.
- Where the function recovers from an error, verify it recovers to the correct state.
- Where cleanup is expected on error, verify cleanup actually ran (check side effects, not just return value).

### Concurrency / Race Conditions
Applies wherever shared state, caches, queues, DB records, or files are involved.
- Spawn N goroutines/threads/tasks calling the function simultaneously on the same resource.
- For write operations: verify exactly one wins, or verify the invariant the design claims.
- For read-then-write (check-then-act): verify the TOCTOU scenario is handled.
- For counters or aggregates: verify the final value is correct regardless of execution order.
- Run with the race detector enabled — see language-specific patterns below.

### Resource Exhaustion
- **Timeout expiry**: use a context/deadline set to expire before the operation can complete. Verify clean shutdown and no leaked goroutines/threads/connections.
- **Connection pool at limit**: set pool size to 1, run N concurrent callers. Verify graceful queue or reject behavior, not a hang.
- **Disk full**: write to a size-limited tmpfs or pre-filled temp directory. Verify the error propagates and no partial file is left behind.
- **OOM boundary**: test with inputs designed to maximise allocation. Profile to verify allocation is bounded.
- **File descriptor limit**: simulate FD exhaustion. Verify the error propagates cleanly.

### External Dependency Failure
Mock every upstream separately. Test each failure mode as an independent test case.

| Scenario | What to inject | What to assert |
|---|---|---|
| HTTP 500 | `{ status: 500, body: "Internal Server Error" }` | Caller receives a retriable error |
| HTTP 429 Rate Limited | `{ status: 429, Retry-After: 1 }` | Caller backs off or surfaces rate-limit error |
| HTTP 200 with error body | `{ status: 200, body: {"error": "quota exceeded"} }` | Error is not silently treated as success |
| Network timeout | Block response until context deadline | Caller receives timeout error; no goroutine leak |
| Connection refused | Immediate connection refused | Caller receives connection error; no retry storm |
| Partial response | Truncate body mid-stream | Caller receives parse error; partial state not committed |
| Malformed JSON/XML | `{"valid": true, "but": "missing closing brace"` | Caller receives deserialization error |
| Success-but-no-effect | Return 200 but do not apply the change | Read-after-write check catches the discrepancy |
| Stale/inconsistent data | Return data contradicting an earlier response | Conflict detected; appropriate error raised |

### Idempotency
Applies to writes, mutations, message handlers, webhook receivers.
- Call the operation once. Record the resulting state.
- Call the operation again with identical input. Assert state is identical to after the first call.
- Call the operation N times. Assert state after N calls equals state after 1 call.
- Special: verify that duplicate messages (e.g., at-least-once delivery) do not cause duplicate processing or double-counting.

---

## 2. Mock & Stub Strategies

**Core principle**: mock at the boundary (external I/O), not inside the unit under test.

| Bad mock | Good mock |
|---|---|
| Replace the function under test with a mock that returns the expected value | Replace the HTTP client, DB conn, or filesystem call with a controllable fake |
| Assert that a mock was called once | Assert on the actual state or output produced |

**HTTP boundaries**: use an in-process test HTTP server — do not hardcode expected URLs.
- Go: `net/http/httptest.NewServer`
- Python: `responses` library or `unittest.mock.patch("requests.get")`
- Node.js: `nock` or `msw` (Mock Service Worker)
- Java: `MockWebServer` (OkHttp) or `WireMock`

**Database boundaries**: prefer a real in-memory DB over mocking the ORM — the ORM interaction is part of what needs testing.
- SQL: SQLite in-memory (`:memory:`) for most cases; Testcontainers for PostgreSQL/MySQL parity
- Redis: `fakeredis` (Python), `miniredis` (Go), `ioredis-mock` (Node.js)
- MongoDB: `mongomock` (Python), `mongodb-memory-server` (Node.js)

**Filesystem**: use a temp directory; clean up in teardown.
- Go: `t.TempDir()` (auto-cleanup)
- Python: `tempfile.mkdtemp()` + `shutil.rmtree` in teardown, or `tmp_path` pytest fixture
- Node.js: `fs.mkdtempSync(os.tmpdir())`

**Time**: inject a clock interface. Never call `time.Now()` / `datetime.now()` / `Date.now()` directly in testable code — it makes time-dependent behavior untestable.

---

## 3. Language-Specific Patterns

### Go

```go
// Always run tests with the race detector
// go test -race -count=1 ./...

// Context timeout: verify deadline exceeded
ctx, cancel := context.WithTimeout(context.Background(), 1*time.Millisecond)
defer cancel()
_, err := DoThing(ctx, input)
require.ErrorIs(t, err, context.DeadlineExceeded)

// Verify no goroutine leak (use goleak)
// import "go.uber.org/goleak"
func TestMain(m *testing.M) {
    goleak.VerifyTestMain(m)
}

// Force concurrent execution for race detection
func TestConcurrentWrites(t *testing.T) {
    t.Parallel()
    var wg sync.WaitGroup
    for i := 0; i < 100; i++ {
        wg.Add(1)
        go func() {
            defer wg.Done()
            err := WriteRecord(ctx, sameID, payload)
            // accept success or conflict; never accept silent data corruption
            if err != nil {
                require.ErrorIs(t, err, ErrConflict)
            }
        }()
    }
    wg.Wait()
    // verify invariant holds after all concurrent writes
    record := MustRead(t, ctx, sameID)
    require.Equal(t, expectedState, record.State)
}

// Parameterize boundary conditions
var boundaryInputs = []struct {
    name  string
    input string
}{
    {"empty", ""},
    {"whitespace", "   "},
    {"null_byte", "\x00"},
    {"very_long", strings.Repeat("a", 100_000)},
}
for _, tc := range boundaryInputs {
    tc := tc
    t.Run(tc.name, func(t *testing.T) {
        t.Parallel()
        _, err := Parse(tc.input)
        require.Error(t, err) // assert on error type/message, not just existence
    })
}
```

### Python

```python
# pytest + unittest.mock

# Parametrize boundary conditions
import pytest

@pytest.mark.parametrize("bad_input", [
    None, "", "   ", [], {}, 0, -1, "\x00", "a" * 100_000, float("nan"), float("inf")
])
def test_rejects_invalid_input(bad_input):
    with pytest.raises((ValueError, TypeError)):
        process(bad_input)

# Mock at HTTP boundary
from unittest.mock import patch
import requests

def test_handles_upstream_500():
    with patch("mymodule.requests.get") as mock_get:
        mock_get.return_value.status_code = 500
        mock_get.return_value.text = "Internal Server Error"
        with pytest.raises(UpstreamError, match="status 500"):
            call_upstream()

def test_handles_network_timeout():
    with patch("mymodule.requests.get") as mock_get:
        mock_get.side_effect = requests.Timeout("timed out")
        with pytest.raises(ServiceUnavailableError):
            call_upstream()

# Concurrency test using threading
import threading

def test_concurrent_writes_are_idempotent():
    results = []
    errors = []
    barrier = threading.Barrier(20)

    def worker():
        barrier.wait()  # force all threads to start simultaneously
        try:
            results.append(write_record(same_id, payload))
        except Exception as e:
            errors.append(e)

    threads = [threading.Thread(target=worker) for _ in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    # invariant: exactly one successful write; rest are conflicts or idempotent successes
    final = read_record(same_id)
    assert final.version == 1  # not 20
```

### Node.js / TypeScript

```typescript
// Jest with nock for HTTP boundary mocking
import nock from 'nock';

beforeEach(() => { nock.cleanAll(); });
afterAll(() => { nock.restore(); });

test('handles upstream 500', async () => {
  nock('https://api.example.com').get('/data').reply(500, { error: 'oops' });
  await expect(fetchData()).rejects.toThrow(/upstream error/i);
});

test('handles HTTP 200 with error body', async () => {
  nock('https://api.example.com').get('/data').reply(200, { error: 'quota exceeded' });
  await expect(fetchData()).rejects.toThrow(/quota exceeded/i);
});

// Parametrize boundary conditions with test.each
test.each([
  ['null', null],
  ['undefined', undefined],
  ['empty string', ''],
  ['whitespace', '   '],
  ['empty array', []],
  ['very long string', 'a'.repeat(100_000)],
])('rejects invalid input: %s', async (_name, input) => {
  await expect(process(input as any)).rejects.toThrow();
});

// Concurrent calls sharing state
test('concurrent writes are safe', async () => {
  const N = 50;
  await Promise.all(
    Array.from({ length: N }, () => writeRecord(sameId, payload))
  );
  const result = await readRecord(sameId);
  expect(result.version).toBe(1); // idempotent: N writes → 1 effective write
});
```

### Java / Kotlin

```java
// MockWebServer (OkHttp) for HTTP boundary
import okhttp3.mockwebserver.*;

@Test
void handlesUpstream500() throws Exception {
    MockWebServer server = new MockWebServer();
    server.enqueue(new MockResponse().setResponseCode(500).setBody("{\"error\":\"oops\"}"));
    server.start();
    
    MyClient client = new MyClient(server.url("/").toString());
    assertThrows(UpstreamException.class, () -> client.fetchData());
    
    server.shutdown();
}

// Concurrent test using CountDownLatch to force simultaneous execution
@Test
void concurrentWritesAreIdempotent() throws Exception {
    int threads = 50;
    CountDownLatch ready = new CountDownLatch(threads);
    CountDownLatch start = new CountDownLatch(1);
    List<Future<?>> futures = new ArrayList<>();
    
    for (int i = 0; i < threads; i++) {
        futures.add(executor.submit(() -> {
            ready.countDown();
            start.await(); // all threads wait here
            return writeRecord(sameId, payload);
        }));
    }
    
    ready.await(); // wait for all threads to be ready
    start.countDown(); // release all threads simultaneously
    
    for (Future<?> f : futures) {
        try { f.get(); } catch (ExecutionException e) {
            assertInstanceOf(ConflictException.class, e.getCause()); // acceptable
        }
    }
    
    Record result = readRecord(sameId);
    assertEquals(1, result.getVersion()); // exactly one effective write
}

// Parametrize boundary conditions (JUnit 5)
@ParameterizedTest
@NullAndEmptySource
@ValueSource(strings = {"   ", "\u0000", "a".repeat(100_000)})
void rejectsInvalidInput(String input) {
    assertThrows(IllegalArgumentException.class, () -> process(input));
}
```

---

## 4. Concurrency Test Techniques

**Forced interleaving**: use barriers, latches, or channels to synchronize goroutines/threads at a precise shared-state decision point, maximising the window for a race to manifest.

**Repeat + race detector**: run the same test 1000 times with the detector enabled.
- Go: `go test -race -count=1000 ./...`
- Python: ThreadSanitizer (TSan) via GCC/Clang builds
- Rust: `cargo test` (ownership prevents most races at compile time; focus on `Arc<Mutex<>>` patterns)
- Java: `-XX:+UnlockDiagnosticVMOptions` + stress-test loop with `@RepeatedTest(1000)`

**Flaky test protocol**: a test that passes 999/1000 times is not a passing test — it's a race condition with a small window. Investigate and fix the root cause; do not mark it `@Flaky` or skip it.

**Deadlock detection**: set a timeout on the entire test. A test that hangs forever is a deadlock. Use `t.Parallel()` + test timeout in Go; `asyncio.wait_for` in Python; `jest.setTimeout` in Node.js; `@Timeout` in JUnit.

**TOCTOU scenario**: explicitly test the sequence: read → external mutation → write. The external mutation must happen between the read and the write. Use a hook or mock to inject the mutation at the precise moment.

---

## 5. Resource Exhaustion Simulation

| Resource | Simulation technique |
|---|---|
| Disk full | Linux: mount a `tmpfs` with `size=1k`; macOS: create a sparse disk image at the size limit; all: pre-fill a temp directory to capacity before the test |
| File descriptor limit | Python: `resource.setrlimit(resource.RLIMIT_NOFILE, (10, 10))`; Go: `syscall.Setrlimit`; Java: subprocess with `ulimit -n 10` |
| Memory | Go: `debug.SetMemoryLimit`; Python: `resource.setrlimit(resource.RLIMIT_AS, ...)`; Java: `-Xmx10m` JVM flag in a test-forked JVM |
| Connection pool | Set pool size / max connections to 1; run N > 1 concurrent callers; verify: request waits or is rejected within the configured timeout — never hangs forever |
| Context deadline | Go: `context.WithTimeout(ctx, time.Nanosecond)`; Python: `asyncio.wait_for(coro, timeout=0.000001)`; Node: `AbortSignal.timeout(0)` |
| Rate limit | Mock the upstream to return 429 on the first N calls, then 200; verify the retry logic backs off correctly and eventually succeeds |

---

## 6. Tests That Prove Nothing — Anti-Patterns

These pass green and produce false confidence. Reject them in code review.

| Anti-pattern | Why it's worthless | Fix |
|---|---|---|
| Mock the function under test to return the expected value | Tests the mock, not the code | Mock only at I/O boundaries (HTTP, DB, filesystem) |
| Assert `err == nil` without checking the result | Proves it didn't throw; not that it did anything correct | Assert on specific output values |
| `assert True` or `expect(true).toBe(true)` | Pure tautology | Assert on real domain values with meaningful failure messages |
| Empty test body that just calls the function | Catches only panics, not wrong results | Add assertions on all relevant output state |
| Test only the happy path | 100% line coverage with 0% branch coverage | Cover every `if err != nil` / error branch explicitly |
| `time.Sleep(500)` to wait for async results | Non-deterministic; flaky on slow CI | Use channels, event callbacks, or `Eventually` with a real timeout |
| Delete the failing assertion instead of fixing the bug | Ensures the test always passes | Fix the implementation; keep the assertion; the test is telling the truth |
| Hard-code expected timestamps or UUIDs | Breaks when the clock or random seed changes | Assert structure and ranges, not exact values; inject deterministic clock/UUID source |
