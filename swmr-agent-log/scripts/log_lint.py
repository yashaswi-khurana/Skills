#!/usr/bin/env python3
"""Lint SWMR agent state logs. Prints a short report; failing lines only.

  log_lint.py <log.md>            schema, lifecycle gates, secrets, FILE entries vs write_scope
  log_lint.py --conflicts <dir>   port collisions and dependency version mismatches across logs
  log_lint.py --orphans <dir>     changed git files no agent's write_scope covers (run from repo root)

Exit 0 = clean, 1 = problems found, 2 = bad usage or missing tool."""
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

SECTIONS = ["IDENTITY & ROLE", "GOAL & ACCEPTANCE CRITERIA", "CURRENT_STATE",
            "IMPLEMENTATION_LEDGER", "ENVIRONMENT_SNAPSHOT (ENV)", "BLOCKERS & ESCALATIONS"]
STATES = {"IDLE", "PLANNING", "IN_PROGRESS", "BLOCKED", "VERIFYING", "COMPLETED", "FAILED"}
SECRET = re.compile(r"(sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{12,}"
                    r"|-----BEGIN [A-Z ]*PRIVATE KEY"
                    r"|\b[A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD)\s*=\s*[^<\s]{8,})")
SUFFIX = ".state.md"


def parse(text):
    """Return ({section: [lines]}, [section order]) with HTML comments removed."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    secs, order, cur = {}, [], None
    for ln in text.splitlines():
        m = re.match(r"^##\s+(.+?)\s*$", ln)
        if m:
            cur = m.group(1)
            secs[cur] = []
            order.append(cur)
        elif cur is not None:
            secs[cur].append(ln)
    return secs, order


def kv(lines):
    """Collect '- key: value' lines into {key_lower: [values]}."""
    d = {}
    for ln in lines:
        m = re.match(r"^\s*[-*]\s*([A-Za-z_]+):\s*(.*)$", ln)
        if m:
            d.setdefault(m.group(1).lower(), []).append(m.group(2).strip())
    return d


def glob_re(g):
    g = g.strip()
    if g.startswith("./"):
        g = g[2:]
    if g.endswith("/"):
        g += "**"
    out, i = "", 0
    while i < len(g):
        if g.startswith("**/", i):
            out += "(?:.*/)?"; i += 3
        elif g.startswith("**", i):
            out += ".*"; i += 2
        elif g[i] == "*":
            out += "[^/]*"; i += 1
        elif g[i] == "?":
            out += "[^/]"; i += 1
        else:
            out += re.escape(g[i]); i += 1
    return re.compile("^" + out + "$")


def scopes_of(identity):
    raw = ",".join(identity.get("write_scope", []))
    return [s.strip() for s in raw.split(",") if s.strip()]


def in_scope(path, scopes):
    path = path[2:] if path.startswith("./") else path
    return any(glob_re(s).match(path) for s in scopes)


def agent_id_of(p):
    n = p.name
    return n[:-len(SUFFIX)] if n.endswith(SUFFIX) else p.stem


def lint(path):
    p = Path(path)
    if not p.is_file():
        print(f"ERROR: log not found: {path}")
        return 1
    text = p.read_text(encoding="utf-8")
    secs, order = parse(text)
    errs, warns = [], []

    for s in SECTIONS:
        if s not in secs:
            errs.append(f"missing section: ## {s}")
    present = [s for s in order if s in SECTIONS]
    if not errs and present != SECTIONS:
        warns.append("sections out of the standard order")

    ident = kv(secs.get(SECTIONS[0], []))
    for k in ("agent_id", "skill", "write_scope"):
        if not any(v and not v.startswith("<") for v in ident.get(k, [])):
            errs.append(f"IDENTITY: '{k}' missing or still a placeholder")
    aid = (ident.get("agent_id") or [""])[0]
    if aid and aid != agent_id_of(p):
        errs.append(f"IDENTITY: agent_id '{aid}' != filename '{agent_id_of(p)}'")

    state = kv(secs.get(SECTIONS[2], []))
    status = (state.get("status") or [""])[0].strip()
    if status not in STATES:
        errs.append(f"CURRENT_STATE: status '{status}' not in {sorted(STATES)}")
    hb = (state.get("heartbeat") or [""])[0]
    try:
        datetime.fromisoformat(hb.replace("Z", "+00:00"))
    except ValueError:
        errs.append(f"CURRENT_STATE: heartbeat '{hb}' is not ISO-8601")
    if not any(v and not v.startswith("<") for v in state.get("step", [])):
        errs.append("CURRENT_STATE: 'step' missing or placeholder")

    ledger = kv(secs.get(SECTIONS[3], []))
    blockers = secs.get(SECTIONS[5], [])
    open_b = [b for b in blockers if re.match(r"^\s*[-*]\s*\[OPEN\]", b)]
    if status == "COMPLETED":
        if not ledger.get("verified"):
            errs.append("COMPLETED without a 'VERIFIED:' ledger line")
        if open_b:
            errs.append(f"COMPLETED with {len(open_b)} [OPEN] blocker(s)")
    if status in ("BLOCKED", "FAILED") and not open_b:
        errs.append(f"{status} without an [OPEN] blocker explaining why")

    scopes = scopes_of(ident)
    own = f".orchestrator/logs/{agent_id_of(p)}{SUFFIX}"
    for f in ledger.get("file", []):
        fp = f.split()[0] if f.split() else ""
        if fp and fp != own and scopes and not in_scope(fp, scopes):
            errs.append(f"FILE outside write_scope: {fp}")

    for i, ln in enumerate(text.splitlines(), 1):
        if SECRET.search(ln):
            errs.append(f"possible secret on line {i}")
    if len(text.splitlines()) > 200:
        warns.append(f"log is {len(text.splitlines())} lines; compact older ledger entries")

    print(f"Log: {p.name} | status: {status or '?'} | scopes: {len(scopes)} | files logged: {len(ledger.get('file', []))}")
    for e in errs:
        print("ERROR:", e)
    for w in warns:
        print("WARN: ", w)
    if not errs and not warns:
        print("OK: no issues found")
    return 1 if errs else 0


def load_dir(d):
    logs = sorted(Path(d).glob("*" + SUFFIX))
    out = []
    for p in logs:
        secs, _ = parse(p.read_text(encoding="utf-8"))
        ident = kv(secs.get(SECTIONS[0], []))
        state = kv(secs.get(SECTIONS[2], []))
        env = kv(secs.get(SECTIONS[4], []))
        out.append((agent_id_of(p), (state.get("status") or [""])[0], ident, env))
    return out


def conflicts(d):
    if not Path(d).is_dir():
        print(f"ERROR: not a directory: {d}")
        return 2
    logs = [x for x in load_dir(d) if x[1] != "FAILED"]
    ports, deps, problems = {}, {}, []
    for aid, _, _, env in logs:
        for v in env.get("port", []):
            m = re.search(r"\d+", v)
            if m:
                ports.setdefault(int(m.group()), set()).add(aid)
        for v in env.get("dep", []):
            m = re.match(r"^(@?[^@=\s]+)(?:@|==)([^\s,]+)", v)
            if m:
                deps.setdefault(m.group(1), {}).setdefault(m.group(2), set()).add(aid)
    for port, who in sorted(ports.items()):
        if len(who) > 1:
            problems.append(f"PORT {port} claimed by: {', '.join(sorted(who))}")
    for name, vers in sorted(deps.items()):
        if len(vers) > 1:
            detail = "; ".join(f"{v} <- {','.join(sorted(a))}" for v, a in sorted(vers.items()))
            problems.append(f"DEP {name} version mismatch: {detail}")
    print(f"Logs scanned: {len(logs)} | conflicts: {len(problems)}")
    for x in problems:
        print("CONFLICT:", x)
    return 1 if problems else 0


def orphans(d):
    if not Path(d).is_dir():
        print(f"ERROR: not a directory: {d}")
        return 2
    if not shutil.which("git"):
        print("ERROR: git not found; cannot list changed files")
        return 2
    r = subprocess.run(["git", "status", "--porcelain", "-uall"], capture_output=True, text=True)
    if r.returncode != 0:
        print("ERROR: not a git repo (run from the repo root):", r.stderr.strip()[:120])
        return 2
    scopes = []
    for _, _, ident, _ in load_dir(d):
        scopes += scopes_of(ident)
    bad = []
    for ln in r.stdout.splitlines():
        path = ln[3:].split(" -> ")[-1].strip().strip('"')
        if path.startswith(".orchestrator/"):
            continue
        if not in_scope(path, scopes):
            bad.append(path)
    print(f"Scopes loaded: {len(scopes)} | changed files outside every scope: {len(bad)}")
    for b in bad:
        print("ORPHAN:", b)
    return 1 if bad else 0


def main(argv):
    if len(argv) == 2 and not argv[1].startswith("--"):
        return lint(argv[1])
    if len(argv) == 3 and argv[1] == "--conflicts":
        return conflicts(argv[2])
    if len(argv) == 3 and argv[1] == "--orphans":
        return orphans(argv[2])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
