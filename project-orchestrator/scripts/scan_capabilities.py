#!/usr/bin/env python3
"""Discovery layer: find skill and sub-agent definition files (frontmatter only).

Usage: python scan_capabilities.py [--json] [--discover] [--match WORDS] [ROOT ...]
  ROOT         scan these folders instead of the defaults
  --discover   also walk the current workspace (depth 6) for any SKILL.md, so unusual layouts are found
  --match W    keep rows whose name/description contains any comma-separated word
Env: ORCH_SKILL_ROOTS=dir1:dir2 adds roots (use for runtimes not listed below).
For persistent, incremental indexing and ranking use skill_index.py, which builds on this module.

Default roots cover Claude (.claude, /mnt/skills) and Antigravity (.agents, .agent, ~/.gemini/config,
~/.gemini/antigravity, ~/.gemini/antigravity-cli incl. plugin skills, ~/.agents).
Exit 0 = scan ran (even if nothing found), 2 = bad usage."""
import json
import os
import re
import sys
from pathlib import Path

DEFAULT_ROOTS = [
    ".agents/skills", ".agent/skills", ".claude/skills", ".claude/agents", "agents", "skills",
    "~/.gemini/config/skills", "~/.gemini/antigravity/skills",
    "~/.gemini/antigravity-cli/skills", "~/.gemini/antigravity-cli/plugins",
    "~/.agents/skills", "~/.claude/skills", "~/.claude/agents",
    "/mnt/skills/public", "/mnt/skills/examples", "/mnt/skills/plugins",
    "/mnt/skills/user", "/mnt/skills/private",
]
PRUNE = {"node_modules", ".git", ".venv", "venv", "__pycache__", "dist", "build", ".next", "target"}


def roots_default():
    return list(DEFAULT_ROOTS) + [r for r in os.environ.get("ORCH_SKILL_ROOTS", "").split(":") if r]


def frontmatter(p):
    try:
        t = p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    m = re.match(r"^---\r?\n(.*?)\r?\n---", t, re.S)
    if not m:
        return None
    fm, key = {}, None
    for ln in m.group(1).splitlines():
        if re.match(r"^[A-Za-z_-]+:", ln):
            k, v = ln.split(":", 1)
            key, v = k.strip(), v.strip().strip("\"'")
            fm[key] = "" if v in (">", "|", ">-", "|-") else v
        elif key and ln[:1] in (" ", "\t"):
            fm[key] = (fm[key] + " " + ln.strip()).strip()
    return fm


def walk(roots, max_depth=4, seen=None):
    """Stat-only walk. Returns ([(kind, Path)], scanned_roots, missing_roots). Reads no file contents."""
    cands, scanned, missing = [], [], []
    seen = seen if seen is not None else set()
    for r in roots:
        root = Path(os.path.expanduser(r))
        if not root.is_dir():
            missing.append(r)
            continue
        scanned.append(r)
        for dp, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in PRUNE]
            if len(Path(dp).relative_to(root).parts) >= max_depth:
                dirs[:] = []
            for f in files:
                p = Path(dp) / f
                kind = "skill" if f == "SKILL.md" else ("agent" if f.endswith(".md") and "agents" in p.parts else None)
                if not kind:
                    continue
                real = str(p.resolve())
                if real in seen:
                    continue
                seen.add(real)
                cands.append((kind, p))
    return cands, scanned, missing


def read_entry(kind, p):
    """Parse one candidate. Returns an entry dict, or None when it has no usable frontmatter."""
    fm = frontmatter(p)
    if not fm or not (fm.get("name") or fm.get("description")):
        return None
    name = fm.get("name") or (p.parent.name if kind == "skill" else p.stem)
    return {"kind": kind, "name": name, "path": str(p), "description": fm.get("description", "")}


def main(argv):
    args, roots, as_json, discover, match = argv[1:], [], False, False, []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--json":
            as_json = True
        elif a == "--discover":
            discover = True
        elif a == "--match" and i + 1 < len(args):
            match = [w.strip().lower() for w in args[i + 1].split(",") if w.strip()]
            i += 1
        elif a.startswith("--"):
            print(__doc__)
            return 2
        else:
            roots.append(a)
        i += 1
    seen = set()
    cands, scanned, missing = walk(roots or roots_default(), 4, seen)
    if discover:
        c2, s2, _ = walk(["."], 6, seen)
        cands += c2
        scanned += [f"{x} (discover, depth 6)" for x in s2]
    found = [e for e in (read_entry(k, p) for k, p in cands) if e]
    if match:
        found = [c for c in found if any(w in (c["name"] + " " + c["description"]).lower() for w in match)]
    if as_json:
        print(json.dumps({"capabilities": found, "scanned": scanned, "missing": missing}, indent=1))
        return 0
    print(f"Found: {len(found)} | roots scanned: {len(scanned)} | missing: {len(missing)}")
    for c in sorted(found, key=lambda x: (x["kind"], x["name"])):
        d = c["description"]
        print(f"{c['kind']:5} | {c['name']} | {c['path']} | {d[:140]}{'...' if len(d) > 140 else ''}")
    if scanned:
        print("scanned:", ", ".join(scanned))
    if missing:
        print("missing:", ", ".join(missing))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
