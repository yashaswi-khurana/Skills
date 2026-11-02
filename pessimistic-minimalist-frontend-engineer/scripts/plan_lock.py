#!/usr/bin/env python3
"""Checksum lock for a plan file (docs/engineering/plan.md).

Usage:
  plan_lock.py lock   <plan.md>
  plan_lock.py verify <plan.md>
  plan_lock.py unlock <plan.md> --reason "<why the plan is flawed>"
  plan_lock.py status <plan.md>

Exit codes: 0 ok | 1 lock violation or not locked (verify) | 2 usage/precondition error.
The sidecar <plan.md>.lock.json stores the hash. Read-only permission is only
advisory (the owner can chmod); the hash is the real enforcement.
"""
import hashlib, json, os, re, stat, sys
from datetime import datetime, timezone
from pathlib import Path

STATUS_RE = re.compile(r"^Status:[ \t]*(DRAFT|LOCKED)\b.*$", re.M)
REQUIRED = ["Requirements", "Repository findings", "Affected files",
            "Implementation blueprint", "Failure analysis", "Plan challenge log",
            "Testing strategy", "Assumptions", "Unresolved risks"]


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def digest(text):
    # Normalize the Status line and line endings so DRAFT -> LOCKED does not change the hash.
    norm = STATUS_RE.sub("Status: -", text.replace("\r\n", "\n"))
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()


def sidecar(plan):
    return plan.with_name(plan.name + ".lock.json")


def load(plan):
    sc = sidecar(plan)
    if sc.is_file():
        try:
            return json.loads(sc.read_text(encoding="utf-8"))
        except ValueError:
            return None
    return None


def write_atomic(path, text):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def set_writable(path, writable):
    try:
        mode = path.stat().st_mode
        path.chmod(mode | stat.S_IWUSR if writable else mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
    except OSError:
        pass  # advisory only


def read_plan(plan):
    if not plan.is_file():
        print(f"ERROR: plan file not found: {plan}"); sys.exit(2)
    text = plan.read_text(encoding="utf-8")
    if len(STATUS_RE.findall(text)) != 1:
        print("ERROR: plan must contain exactly one line 'Status: DRAFT' or 'Status: LOCKED'"); sys.exit(2)
    return text


def check_verify(plan, text, state):
    """Return (ok, message)."""
    if state is None:
        return False, "NO LOCK: sidecar missing or unreadable; plan was never locked"
    if state.get("state") != "locked":
        return False, f"NOT LOCKED: plan is in state '{state.get('state')}' (revision {state.get('revision')})"
    if not re.search(r"^Status:[ \t]*LOCKED\b", text, re.M):
        return False, "LOCK VIOLATION: Status line no longer says LOCKED"
    got = digest(text)
    if got != state.get("sha256"):
        return False, f"LOCK VIOLATION: plan changed since lock (expected {state['sha256'][:12]}, got {got[:12]})"
    return True, f"OK: locked, revision {state['revision']}, sha256 {got[:12]}"


def cmd_lock(plan):
    text = read_plan(plan)
    state = load(plan)
    if re.search(r"^Status:[ \t]*LOCKED\b", text, re.M):
        ok, msg = check_verify(plan, text, state)
        print(("ALREADY " if ok else "") + msg); return 0 if ok else 1
    if state and state.get("state") == "locked" and digest(text) != state.get("sha256"):
        print("LOCK VIOLATION: Status was set to DRAFT by hand and the content changed since lock.")
        print("  Run 'unlock --reason \"...\"' so the revision and its reason are recorded."); return 1
    problems = [f"missing section '## {h}'" for h in REQUIRED
                if not re.search(rf"^##[ \t]+{re.escape(h)}\b", text, re.M | re.I)]
    tbd = [str(i) for i, ln in enumerate(text.splitlines(), 1) if re.search(r"\bTBD\b", ln)]
    if tbd:
        problems.append("unfilled 'TBD' on lines " + ", ".join(tbd[:10]) + (" ..." if len(tbd) > 10 else ""))
    if problems:
        print("REFUSED: plan is not ready to lock")
        for p in problems: print("  -", p)
        return 2
    rev = (state or {}).get("revision", 1)
    h = digest(text)
    write_atomic(plan, STATUS_RE.sub(f"Status: LOCKED (revision {rev})", text, count=1))
    write_atomic(sidecar(plan), json.dumps({"plan": plan.name, "state": "locked", "revision": rev,
        "sha256": h, "locked_at": now(), "history": (state or {}).get("history", [])}, indent=2) + "\n")
    set_writable(plan, False)
    print(f"LOCKED: revision {rev}, sha256 {h[:12]}"); return 0


def cmd_verify(plan):
    text = read_plan(plan)
    ok, msg = check_verify(plan, text, load(plan))
    print(msg); return 0 if ok else 1


def cmd_unlock(plan, reason):
    reason = " ".join(reason.split())
    if not reason:
        print("ERROR: --reason is required and must say why the plan is flawed"); return 2
    text = read_plan(plan)
    state = load(plan)
    if state is None or state.get("state") != "locked":
        print("ERROR: plan is not locked; nothing to unlock"); return 2
    ok, _ = check_verify(plan, text, state)
    rev = state["revision"]; nxt = rev + 1
    set_writable(plan, True)
    entry = f"- Revision {rev} unlocked {now()}{'' if ok else ' (WARNING: file had been edited while locked)'}: {reason}"
    text = STATUS_RE.sub(f"Status: DRAFT (revision {nxt})", text, count=1)
    if re.search(r"^##[ \t]+Revision history\b", text, re.M | re.I):
        text = text.rstrip("\n") + "\n" + entry + "\n"
    else:
        text = text.rstrip("\n") + "\n\n## Revision history\n" + entry + "\n"
    write_atomic(plan, text)
    state["history"].append({"revision": rev, "sha256": state["sha256"], "locked_at": state["locked_at"],
                             "unlocked_at": now(), "reason": reason, "tampered": not ok})
    state.update(state="unlocked", revision=nxt, sha256=None)
    write_atomic(sidecar(plan), json.dumps(state, indent=2) + "\n")
    print(f"UNLOCKED: now DRAFT revision {nxt}; reason recorded in plan. Re-run Phase 1 before relocking."); return 0


def cmd_status(plan):
    text = read_plan(plan)
    state = load(plan)
    m = STATUS_RE.search(text).group(0)
    print(f"{m} | sidecar: {'none' if state is None else state.get('state')}")
    if state and state.get("state") == "locked":
        print(check_verify(plan, text, state)[1])
    return 0


def main(argv):
    if len(argv) < 3 or argv[1] not in {"lock", "verify", "unlock", "status"}:
        print(__doc__); return 2
    plan = Path(argv[2])
    if argv[1] == "unlock":
        rest = argv[3:]
        reason = rest[rest.index("--reason") + 1] if "--reason" in rest and rest.index("--reason") + 1 < len(rest) else ""
        return cmd_unlock(plan, reason)
    return {"lock": cmd_lock, "verify": cmd_verify, "status": cmd_status}[argv[1]](plan)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
