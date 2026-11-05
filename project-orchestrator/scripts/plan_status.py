#!/usr/bin/env python3
"""Work out which step the project is on and what to dispatch next.

Usage: python plan_status.py [--plan P] [--logs D] [--index I] [--done WP1,WP2] [--top N] [--all]
  --plan   plan.json            (default .orchestrator/plan.json)
  --logs   agent logs folder    (default .orchestrator/logs)
  --index  capability index     (default .orchestrator/index/capabilities.json)
  --done   orchestrator-owned packages (contract/integration) you have finished; also read from
           .orchestrator/done.txt (one package id per line)
  --all    suggest a capability for every package without a skill, not only ready ones

States: ACCEPTED, AWAITING_REVIEW, NEEDS_REPAIR, REVIEW_FAILED, RUNNING, BLOCKED, FAILED, READY, WAITING.
A build package is ACCEPTED only when a review package covering it logged VERDICT: PASS.
For each ready package it refreshes the index and ranks capabilities against the package's own text
(no names built in); review packages exclude the skills used by the work they review.
Exit 0 = report printed, 2 = unreadable plan or dependency cycle."""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import skill_index as si  # noqa: E402

RUNNING = {"IDLE", "PLANNING", "IN_PROGRESS", "VERIFYING"}


def kind_of(p):
    return p.get("kind") or ("contract" if p.get("owner") == "orchestrator" else "build")


def read_log(path):
    t = re.sub(r"<!--.*?-->", "", Path(path).read_text(encoding="utf-8"), flags=re.S)

    def first(rx):
        m = re.search(rx, t, re.M)
        return m.group(1).strip() if m else None
    verdicts = re.findall(r"^\s*[-*]\s*VERDICT:\s*(PASS|FAIL)", t, re.M | re.I)
    return {"wp": first(r"^\s*[-*]\s*work_package:\s*(\S+)"), "status": first(r"^\s*[-*]\s*status:\s*(\S+)"),
            "verdict": verdicts[-1].upper() if verdicts else None,
            "open": len(re.findall(r"^\s*[-*]\s*\[OPEN\]", t, re.M))}


def find_log(logs, pkg):
    mine = [l for l in logs if l["wp"] == pkg["id"]]
    pref = [l for l in mine if l["agent"] == pkg.get("owner")]
    return (pref or mine or [None])[0]


def main(argv):
    ap = argparse.ArgumentParser(prog="plan_status.py")
    ap.add_argument("--plan", default=".orchestrator/plan.json")
    ap.add_argument("--logs", default=".orchestrator/logs")
    ap.add_argument("--index", default=si.DEFAULT_INDEX)
    ap.add_argument("--done", default="")
    ap.add_argument("--top", type=int, default=3)
    ap.add_argument("--all", action="store_true")
    try:
        a = ap.parse_args(argv[1:])
    except SystemExit as e:
        return 2 if e.code else 0
    try:
        plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        print(f"ERROR: cannot read plan: {e}")
        return 2
    pk = {p["id"]: p for p in plan.get("packages", []) if p.get("id")}
    deps = {k: [d for d in p.get("depends_on", []) if d in pk] for k, p in pk.items()}

    memo = {}

    def wave(k, stack=()):
        if k in stack:
            raise RecursionError(k)
        if k not in memo:
            memo[k] = 0 if not deps[k] else 1 + max(wave(d, stack + (k,)) for d in deps[k])
        return memo[k]
    try:
        waves = {k: wave(k) for k in pk}
    except RecursionError as e:
        print(f"ERROR: dependency cycle at {e}; run plan_dag.py")
        return 2

    done = {x.strip() for x in a.done.split(",") if x.strip()}
    dn = Path(a.plan).parent / "done.txt"
    if dn.is_file():
        done |= {x.strip() for x in dn.read_text().splitlines() if x.strip()}
    logs = []
    if Path(a.logs).is_dir():
        for f in sorted(Path(a.logs).glob("*.state.md")):
            d = read_log(f)
            d["agent"] = f.name[:-len(".state.md")]
            logs.append(d)

    state, detail = {}, {}
    # reviews first: they depend only on logs
    for k, p in pk.items():
        if kind_of(p) != "review":
            continue
        lg = find_log(logs, p)
        if not lg:
            state[k] = "NOT_STARTED"
        elif lg["status"] == "COMPLETED":
            state[k] = {"PASS": "ACCEPTED", "FAIL": "REVIEW_FAILED"}.get(lg["verdict"], "RUNNING")
            detail[k] = f"verdict {lg['verdict'] or 'missing'}"
        else:
            state[k] = lg["status"] if lg["status"] in ("BLOCKED", "FAILED") else "RUNNING"
    for k, p in pk.items():
        kd = kind_of(p)
        if kd == "review":
            continue
        if kd in ("contract", "integration") and p.get("owner") == "orchestrator":
            state[k] = "ACCEPTED" if k in done else "NOT_STARTED"
            continue
        lg = find_log(logs, p)
        if not lg:
            state[k] = "NOT_STARTED"
        elif lg["status"] == "COMPLETED":
            revs = [r for r, q in pk.items() if kind_of(q) == "review" and k in q.get("reviews", [])]
            if kd != "build" or not revs:
                state[k] = "ACCEPTED"
            elif any(state.get(r) == "ACCEPTED" for r in revs):
                state[k] = "ACCEPTED"
            elif any(state.get(r) == "REVIEW_FAILED" for r in revs):
                state[k] = "NEEDS_REPAIR"
            else:
                state[k] = "AWAITING_REVIEW"
        else:
            state[k] = lg["status"] if lg["status"] in ("BLOCKED", "FAILED") else "RUNNING"
        if lg and lg["open"]:
            detail[k] = f"{lg['open']} open blocker(s)"
    for k in list(state):
        if state[k] != "NOT_STARTED":
            continue
        ok_states = {"ACCEPTED", "AWAITING_REVIEW", "NEEDS_REPAIR"} if kind_of(pk[k]) == "review" else {"ACCEPTED"}
        state[k] = "READY" if all(state.get(d) in ok_states for d in deps[k]) else "WAITING"
    open_waves = [waves[k] for k in pk if state[k] != "ACCEPTED"]
    cur = min(open_waves) if open_waves else None
    counts = {}
    for s in state.values():
        counts[s] = counts.get(s, 0) + 1
    print(f"Plan: {len(pk)} packages | current wave: {cur if cur is not None else 'none (all accepted)'} | "
          + ", ".join(f"{v} {k}" for k, v in sorted(counts.items())))
    for k in sorted(pk, key=lambda x: (waves[x], x)):
        p = pk[k]
        extra = f" ({detail[k]})" if k in detail else ""
        print(f"  w{waves[k]} {k} [{kind_of(p)}] {p.get('owner')} -> {state[k]}{extra}")

    want = [k for k in pk if pk[k].get("owner") != "orchestrator"
            and (state[k] == "READY" or (a.all and not (pk[k].get("skill") or "").strip()))]
    ready_self = [k for k in pk if pk[k].get("owner") == "orchestrator" and state[k] == "READY"]
    for k in sorted(ready_self, key=lambda x: (waves[x], x)):
        print(f"NEXT (yours): {k} [{kind_of(pk[k])}] is orchestrator-owned; do it yourself, then append {k} to .orchestrator/done.txt")
    if not want:
        if not ready_self:
            print("NEXT: nothing ready to dispatch" if cur is not None else "NEXT: close out (all packages accepted)")
        return 0
    idx, summ = si.refresh(a.index)
    if summ["added"] or summ["changed"] or summ["removed"]:
        si.print_summary(summ)
    print("NEXT (ready to dispatch):" if not a.all else "SUGGESTIONS:")
    for k in sorted(want, key=lambda x: (waves[x], x)):
        p = pk[k]
        assigned = (p.get("skill") or "").strip()
        text = f"{kind_of(p)} {p.get('title', '')} {p.get('acceptance', '')}"
        excl = []
        if kind_of(p) == "review":
            for t in p.get("reviews", []):
                if t in pk:
                    excl.append((pk[t].get("skill") or "").strip())
        res, verdict = si.rank(si.all_entries(idx), text, a.top, exclude=excl)
        tag = f"assigned: {assigned}" if assigned and assigned.lower() != "none" else "no skill assigned"
        print(f"  {k} [{kind_of(p)}] {p.get('owner')} | {tag} | match: {verdict}")
        for r in res:
            print(f"      - {r['name']} [{r['kind']}] score={r['score']} matched: {','.join(r['matched'])}")
        if verdict in ("WEAK", "NONE"):
            print("      ! no strong match: treat as a capability gap (ad-hoc worker profile or ask the user)")
        elif verdict == "CLOSE":
            print("      ! top candidates are close: open both descriptions and pick on fit")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
