# Metrics Rubric (Pass 3)

Contents: Cognitive Complexity · Working Memory · Method Length · Quality Score · Refactor playbook · Tooling

## Cognitive Complexity (budget <= 10)

Based on the SonarSource definition. Count per function, including nested lambdas/closures in the enclosing function.

**+1 (structural increment)** for each of:
`if`, `else if`, `else`, ternary/conditional expression, `switch`/`match` (once, not per case), `for`, `foreach`, `while`, `do-while`, `catch`, `goto`, labeled `break`/`continue`, each *sequence* of like boolean operators (`a && b && c` = +1; `a && b || c` = +2), recursion (+1 per recursive call site).

**+nesting level (nesting increment)** added on top of the +1 for `if`, ternary, `switch`, loops, and `catch` when they are nested inside another such construct, a lambda, or a nested function. `else if` and `else` get +1 but no nesting increment.

**+0:** early `return`/`continue`/`break` without a label, `try`/`finally` blocks themselves, null-coalescing shorthand (`??`, `?.`), straight-line code. Flat guard clauses are cheap by design; that is the point.

Worked example (score = 8):

```python
def f(items, strict):            # 0
    for it in items:             # +1
        if it.ok:                # +2  (1 + nesting 1)
            if strict and it.v:  # +4  (1 + nesting 2, +1 for the && sequence)
                handle(it)
        elif it.retry:           # +1  (no nesting increment on else-if)
            retry(it)
```
Total = 1 + 2 + 4 + 1 = 8.

## Working Memory (budget <= 7)

At the *deepest or densest point* in the function, count the distinct items a reader must hold in their head simultaneously:

- each live local variable or parameter still needed later (+1 each)
- each active loop iterator / accumulator (+1 each)
- each distinct boolean condition that must still be true in the current branch (+1 each)
- each open resource, lock, or transaction (+1 each)
- `self`/`this` fields read or mutated in the region beyond the first two (+1 each)

Do not count: constants, imports, names used only once on the same line, variables whose last use already passed.

Reduce by: extracting a cohesive block into a function whose inputs are explicit, scoping variables tightly, replacing parallel variables with one small structure, and early-returning to drop condition state.

## Method Length (budget <= 35)

Count lines from the signature through the closing brace/dedent. Exclude blank lines and comment-only lines. Decorators and docstrings: docstrings excluded, decorators excluded. Length alone is a weak signal; when length is the only breach, flag only if a clean extraction point exists.

## Quality Score (flag < 65%)

Deterministic approximation. State in the review that it is an approximation if the user asks; never claim it equals any vendor's proprietary number.

```
score = 100
      - min(40, max(0, CC - 10) * 3)         # cognitive complexity penalty
      - min(20, max(0, WM - 7)  * 5)         # working memory penalty
      - min(25, max(0, LEN - 35))            # method length penalty (1 pt per extra line)
      - min(15, max(0, MAX_NEST - 3) * 5)    # nesting depth penalty
score = max(0, score)
```

Worked: CC 17, WM 9, LEN 52, nesting 4 -> 100 - 21 - 10 - 17 - 5 = **47%** -> flagged.

Verdict column values: `OK` (all budgets met, score >= 65), `Watch` (score >= 65 but a single budget is breached), `Refactor` (score < 65).

## Refactor playbook (pick the cheapest that lowers the metric)

1. **Guard clauses.** Invert conditions and return early to flatten nesting.
   Before (CC 6): `if a: if b: if c: work()` -> After (CC 3): `if not a: return` / `if not b: return` / `if not c: return` / `work()`.
2. **Merge conditionals.** Combine adjacent `if` blocks with identical bodies into one condition (watch short-circuit order and side effects).
3. **Hoist loop invariants.** Move computation, lookups, and allocations that do not depend on the iterator out of the loop; also hoist a repeated inner `if` into a pre-filtered collection.
4. **Extract function.** Pull out a block with a clear name and <= 4 inputs. Prefer pure functions.
5. **Table dispatch.** Replace long `if/elif` or nested ternary chains on one discriminant with a dict/map/`match`.
6. **Replace flag parameters** with two functions when a boolean parameter splits the body into two paths.

Every refactor must preserve: return values for all inputs, exception types and ordering of side effects, falsy/empty-input behavior, and public signatures. Re-trace one empty-input case and one boundary case through the new code before emitting it.

## Tooling (prefer measured values)

| Language | Command | Notes |
|---|---|---|
| Python | `radon cc -s -a <path>`; `ruff check --select C901 --config "lint.mccabe.max-complexity=10"`; `flake8 --max-cognitive-complexity=10` (needs `flake8-cognitive-complexity`) | radon/C901 are cyclomatic, not cognitive; label them "cyclomatic" if used |
| JS/TS | `eslint --rule '{"sonarjs/cognitive-complexity":["error",10]}'` (needs `eslint-plugin-sonarjs`) | true cognitive complexity |
| Go | `gocognit -over 10 .` | true cognitive complexity |
| Java/Kotlin | SonarQube/`sonar-scanner` output, or PMD `CognitiveComplexity` | |
| Multi-language | `lizard -C 10 -L 35 -a 7 <path>` | cyclomatic + length + params |

If a tool reports cyclomatic complexity, do not put it in the Cognitive Complexity column as if equal. Hand-compute cognitive complexity for flagged functions, or mark the column `~`.
