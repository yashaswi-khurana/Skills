#!/usr/bin/env python3
"""Validate a project plan. Usage: python plan_dag.py plan.json

Checks: required fields, duplicate ids, unknown dependencies, cycles, requirement coverage,
the independent-review gate, and write-scope overlap between packages that can run concurrently (different owners, no
dependency path between them). Overlap detection is conservative: it compares the literal
path prefix before the first wildcard, so it may flag disjoint globs such as src/*.py vs src/a/x.py.
Package "kind": contract | build | review | integration (default: contract if owner is
"orchestrator", else build). Every build package must be covered by a review package
("reviews": [ids]) owned by a different agent, depending on it, writing only under
.orchestrator/reviews/. Integration packages must depend on every review. A top-level
"review_waiver": "<reason the user approved>" skips the gate with a warning.
Prints waves and issues. Exit 0 = clean, 1 = errors, 2 = bad usage."""
import json
import sys
from collections import defaultdict


def prefix(glob):
    segs = []
    for s in glob.strip().lstrip("./").strip("/").split("/"):
        if any(c in s for c in "*?["):
            break
        segs.append(s)
    return segs


def overlap(a, b):
    pa, pb = prefix(a), prefix(b)
    n = min(len(pa), len(pb))
    return pa[:n] == pb[:n]


KINDS = {"contract", "build", "review", "integration"}


def kind_of(p):
    return p.get("kind") or ("contract" if p.get("owner") == "orchestrator" else "build")


def main(path):
    try:
        plan = json.load(open(path, encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        print(f"ERROR: cannot read plan: {e}")
        return 2
    errs = []
    pkgs = plan.get("packages", [])
    reqs = {r.get("id") for r in plan.get("requirements", [])}
    if not pkgs:
        print("ERROR: plan has no packages")
        return 1

    by_id = {}
    for p in pkgs:
        pid = p.get("id")
        if not pid:
            errs.append("package without id")
            continue
        if pid in by_id:
            errs.append(f"duplicate package id: {pid}")
        by_id[pid] = p
        for k in ("owner", "acceptance"):
            if not p.get(k):
                errs.append(f"{pid}: missing '{k}'")
        if not p.get("write_scope"):
            errs.append(f"{pid}: empty write_scope (every package needs an ownership boundary)")
        if kind_of(p) not in KINDS:
            errs.append(f"{pid}: unknown kind '{kind_of(p)}' (use {sorted(KINDS)})")

    deps = {}
    for pid, p in by_id.items():
        deps[pid] = list(p.get("depends_on", []))
        for d in deps[pid]:
            if d not in by_id:
                errs.append(f"{pid}: unknown dependency {d}")
    deps = {k: [d for d in v if d in by_id] for k, v in deps.items()}

    # Kahn's algorithm: waves are longest-path layers.
    indeg = {k: len(v) for k, v in deps.items()}
    children = defaultdict(list)
    for k, v in deps.items():
        for d in v:
            children[d].append(k)
    wave, ready, seen = {}, [k for k, n in indeg.items() if n == 0], 0
    for k in ready:
        wave[k] = 0
    while ready:
        k = ready.pop(0)
        seen += 1
        for c in children[k]:
            wave[c] = max(wave.get(c, 0), wave[k] + 1)
            indeg[c] -= 1
            if indeg[c] == 0:
                ready.append(c)
    cyc = sorted(k for k, n in indeg.items() if n > 0)
    if cyc:
        errs.append(f"dependency cycle involving: {', '.join(cyc)}")

    anc = {}

    def ancestors(k):
        if k not in anc:
            s = set()
            for d in deps[k]:
                s |= {d} | ancestors(d)
            anc[k] = s
        return anc[k]

    if not cyc:
        ids = sorted(by_id)
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                if by_id[a].get("owner") == by_id[b].get("owner"):
                    continue
                if a in ancestors(b) or b in ancestors(a):
                    continue
                for sa in by_id[a].get("write_scope", []):
                    for sb in by_id[b].get("write_scope", []):
                        if overlap(sa, sb):
                            errs.append(f"concurrent scope overlap: {a} '{sa}' vs {b} '{sb}'")

    waiver = (plan.get("review_waiver") or "").strip()
    warns = []
    reviewed = defaultdict(list)
    for pid, p in by_id.items():
        if kind_of(p) != "review":
            continue
        for tgt in p.get("reviews", []):
            if tgt not in by_id:
                errs.append(f"{pid}: reviews unknown package {tgt}")
                continue
            reviewed[tgt].append(pid)
            if by_id[tgt].get("owner") == p.get("owner"):
                errs.append(f"{pid}: reviewer '{p.get('owner')}' is the author of {tgt} (review must be independent)")
        for s in p.get("write_scope", []):
            if not s.startswith(".orchestrator/reviews/"):
                errs.append(f"{pid}: reviewer scope '{s}' must stay under .orchestrator/reviews/ (reviewers are read-only on source)")
    if waiver:
        warns.append(f"review gate waived: {waiver}")
    else:
        for pid, p in by_id.items():
            if kind_of(p) == "build" and pid not in reviewed:
                errs.append(f"{pid}: build package has no independent review package")
        if not cyc:
            for pid, p in by_id.items():
                if kind_of(p) == "review":
                    for tgt in p.get("reviews", []):
                        if tgt in by_id and tgt not in ancestors(pid):
                            errs.append(f"{pid}: must depend on {tgt} (it reviews that package)")
                if kind_of(p) == "integration":
                    for rid in (r for r, q in by_id.items() if kind_of(q) == "review"):
                        if rid not in ancestors(pid):
                            errs.append(f"{pid}: integration must depend on review {rid}")

    covered = set()
    for pid, p in by_id.items():
        for r in p.get("covers", []):
            covered.add(r)
            if reqs and r not in reqs:
                errs.append(f"{pid}: covers unknown requirement {r}")
    for r in sorted(x for x in reqs - covered if x):
        errs.append(f"requirement not covered by any package: {r}")

    print(f"Packages: {len(by_id)} | reviews: {sum(1 for q in by_id.values() if kind_of(q) == 'review')} | requirements: {len(reqs)} | waves: {(max(wave.values()) + 1) if wave and not cyc else '?'}")
    if not cyc:
        for w in range(max(wave.values()) + 1):
            row = [f"{k}({by_id[k].get('owner')})" for k in sorted(by_id) if wave.get(k) == w]
            print(f"wave {w}: {', '.join(row)}")
    for w in warns:
        print("WARN: ", w)
    for e in errs:
        print("ERROR:", e)
    if not errs:
        print("OK: plan is consistent")
    return 1 if errs else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
