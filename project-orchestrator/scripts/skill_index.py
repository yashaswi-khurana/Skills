#!/usr/bin/env python3
"""Persistent, incremental index of skills and sub-agents, with generic relevance ranking.

  skill_index.py update [--discover] [ROOT ...]   build or refresh; re-reads only new/changed files
  skill_index.py check                            stat-only staleness test (exit 1 if stale, no writes)
  skill_index.py query "task text" [--top N] [--kind skill|agent] [--exclude a,b] [--no-refresh] [--json]
  skill_index.py add --name N --kind agent --desc "..."   register a capability the host reports (not on disk)
Common: --index PATH (default .orchestrator/index/capabilities.json).

No skill names are built in. Ranking is BM25 over each entry's name and description; a description's own
"Do NOT use ..." sentences count against a match. Query refreshes the index first (cheap: file stats only),
so tools introduced later are picked up automatically.
Exit 0 = ok, 1 = stale (check) or nothing found (query), 2 = bad usage."""
import argparse
import json
import math
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scan_capabilities as sc  # noqa: E402

DEFAULT_INDEX = ".orchestrator/index/capabilities.json"
STOP = set("""the and for with that this these those from into over under your you our their its are was were been being
have has had not but all any can will should must may also than then such use used using when where which what who whom
how why via per each other more most some only own same too very just about after before between both during out off
one two new make makes made get gets got set sets""".split())
NEG = re.compile(r"(?i)\b(do not|don't|never|should not|shouldn't)\s+(use|trigger|invoke|apply|call)\b|^\s*not for\b")
STOP |= set("to of in on at by is it as or an be do if so no we up us my me am he".split())
SUFFIXES = ("ing", "ers", "er", "ed", "es", "s")


def stem(w):
    for _ in range(2):
        for suf in SUFFIXES:
            if len(w) > len(suf) + 3 and w.endswith(suf):
                w = w[:-len(suf)]
                break
        else:
            break
    return w


def toks(text):
    return [stem(w) for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) >= 2 and w not in STOP]


def split_desc(desc):
    pos, neg = [], []
    for s in re.split(r"(?<=[.!?])\s+", desc):
        (neg if NEG.search(s) else pos).append(s)
    return " ".join(pos), " ".join(neg)


# ---------------------------------------------------------------- index storage

def load(ip):
    try:
        return json.loads(Path(ip).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"version": 1, "entries": [], "host_entries": [], "skipped": {}, "extra_roots": [], "discover": False}


def save(ip, idx):
    p = Path(ip)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(idx, indent=1), encoding="utf-8")
    os.replace(tmp, p)


def refresh(ip, extra_roots=None, discover=False, check_only=False):
    """Bring the index up to date. Unchanged files (same mtime and size) are never re-read."""
    idx = load(ip)
    idx.setdefault("host_entries", [])
    idx.setdefault("skipped", {})
    if extra_roots:
        idx["extra_roots"] = sorted(set(idx.get("extra_roots", [])) | set(extra_roots))
    idx["discover"] = bool(idx.get("discover") or discover)
    seen_real = set()
    cands, scanned, missing = sc.walk(sc.roots_default() + idx.get("extra_roots", []), 4, seen_real)
    if idx["discover"]:
        c2, s2, _ = sc.walk(["."], 6, seen_real)
        cands += c2
        scanned += [f"{x} (discover)" for x in s2]
    old = {e["path"]: e for e in idx["entries"]}
    entries, skipped = [], {}
    added, changed, removed, unchanged = [], [], [], 0
    seen = set()
    for kind, p in cands:
        key = str(p)
        st = p.stat()
        sig = [st.st_mtime_ns, st.st_size]
        seen.add(key)
        o = old.get(key)
        if o and [o["mtime_ns"], o["size"]] == sig:
            entries.append(o)
            unchanged += 1
            continue
        if idx["skipped"].get(key) == sig:
            skipped[key] = sig
            unchanged += 1
            continue
        if check_only:
            (changed if o else added).append(o["name"] if o else Path(key).parent.name)
            continue
        e = sc.read_entry(kind, p)
        if not e:
            skipped[key] = sig
            continue
        e.update(mtime_ns=sig[0], size=sig[1], source="disk")
        (changed if o else added).append(e["name"])
        entries.append(e)
    for key, o in old.items():
        if key not in seen:
            removed.append(o["name"])
    summary = {"added": added, "changed": changed, "removed": removed, "unchanged": unchanged,
               "scanned": scanned, "missing": missing}
    if not check_only:
        idx["entries"], idx["skipped"] = entries, skipped
        save(ip, idx)
    summary["total"] = len(idx["entries"] if not check_only else old) + len(idx["host_entries"])
    return idx, summary


def all_entries(idx):
    return list(idx["entries"]) + list(idx.get("host_entries", []))


# ---------------------------------------------------------------- ranking

def rank(entries, qtext, top=5, kind=None, exclude=()):
    """Return (results, verdict). verdict: STRONG | CLOSE | WEAK | NONE."""
    excl = {x.strip().lower() for x in exclude if x.strip()}
    docs = []
    for e in entries:
        pos, neg = split_desc(e.get("description", ""))
        nt = toks(re.sub(r"[-_]", " ", e["name"]))
        pt = toks(pos)
        docs.append({"e": e, "tokens": nt * 2 + pt, "name": set(nt), "neg": set(toks(neg)) - set(nt) - set(pt)})
    n = max(len(docs), 1)
    avg = sum(len(d["tokens"]) for d in docs) / n or 1
    df = {}
    for d in docs:
        for t in set(d["tokens"]):
            df[t] = df.get(t, 0) + 1
    q = sorted(set(toks(qtext)))
    results = []
    for d in docs:
        e = d["e"]
        if (kind and e["kind"] != kind) or e["name"].lower() in excl:
            continue
        score, matched, penalized = 0.0, [], []
        for t in q:
            idf = math.log(1 + (n - df.get(t, 0) + 0.5) / (df.get(t, 0) + 0.5))
            tf = d["tokens"].count(t)
            if tf:
                score += idf * tf * 2.5 / (tf + 1.5 * (0.25 + 0.75 * len(d["tokens"]) / avg))
                matched.append(t)
                if t in d["name"]:
                    score += 0.5 * idf
            if t in d["neg"]:
                score -= 0.75 * idf
                penalized.append(t)
        if matched or penalized:
            results.append({"name": e["name"], "kind": e["kind"], "score": round(score, 2), "matched": matched,
                            "penalized": penalized, "path": e.get("path", "(host)"), "description": e.get("description", "")})
    results.sort(key=lambda r: -r["score"])
    results = [r for r in results if r["score"] > 0][:top]
    if not results:
        return [], "NONE"
    if len(results[0]["matched"]) < 2:
        return results, "WEAK"
    if len(results) > 1 and results[1]["score"] >= 0.85 * results[0]["score"]:
        return results, "CLOSE"
    return results, "STRONG"


# ---------------------------------------------------------------- CLI

def print_summary(s):
    print(f"Index: {s['total']} entries | new: {len(s['added'])} | changed: {len(s['changed'])} | "
          f"removed: {len(s['removed'])} | unchanged: {s['unchanged']} | roots scanned: {len(s['scanned'])}")
    for label, key in (("new", "added"), ("changed", "changed"), ("removed", "removed")):
        if s[key]:
            print(f"  {label}: {', '.join(sorted(s[key]))}")


def main(argv):
    ap = argparse.ArgumentParser(prog="skill_index.py", add_help=True)
    ap.add_argument("--index", default=DEFAULT_INDEX)
    sub = ap.add_subparsers(dest="cmd", required=True)
    u = sub.add_parser("update")
    u.add_argument("--discover", action="store_true")
    u.add_argument("roots", nargs="*")
    sub.add_parser("check")
    q = sub.add_parser("query")
    q.add_argument("text")
    q.add_argument("--top", type=int, default=5)
    q.add_argument("--kind", choices=["skill", "agent"])
    q.add_argument("--exclude", default="")
    q.add_argument("--no-refresh", action="store_true")
    q.add_argument("--json", action="store_true")
    a = sub.add_parser("add")
    a.add_argument("--name", required=True)
    a.add_argument("--kind", choices=["skill", "agent"], default="agent")
    a.add_argument("--desc", required=True)
    try:
        args = ap.parse_args(argv[1:])
    except SystemExit as e:
        return 2 if e.code else 0

    if args.cmd == "update":
        _, s = refresh(args.index, args.roots, args.discover)
        print_summary(s)
        return 0
    if args.cmd == "check":
        _, s = refresh(args.index, check_only=True)
        stale = bool(s["added"] or s["changed"] or s["removed"])
        print(("STALE" if stale else "FRESH") + f": new {len(s['added'])}, changed {len(s['changed'])}, removed {len(s['removed'])}")
        return 1 if stale else 0
    if args.cmd == "add":
        idx = load(args.index)
        idx.setdefault("host_entries", [])
        idx["host_entries"] = [e for e in idx["host_entries"] if e["name"] != args.name]
        idx["host_entries"].append({"kind": args.kind, "name": args.name, "path": "(host)", "description": args.desc, "source": "host"})
        save(args.index, idx)
        print(f"Registered host capability: {args.name} [{args.kind}]")
        return 0
    # query
    if args.no_refresh and Path(args.index).is_file():
        idx, s = load(args.index), None
    else:
        idx, s = refresh(args.index)
    if s and (s["added"] or s["changed"] or s["removed"]):
        print_summary(s)
    res, verdict = rank(all_entries(idx), args.text, args.top, args.kind, args.exclude.split(","))
    if args.json:
        print(json.dumps({"verdict": verdict, "results": res}, indent=1))
    else:
        print(f"verdict: {verdict} | index: {len(all_entries(idx))} entries")
        for i, r in enumerate(res, 1):
            pen = f" | against: {','.join(r['penalized'])}" if r["penalized"] else ""
            print(f"{i}. {r['name']} [{r['kind']}] score={r['score']} | matched: {','.join(r['matched'])}{pen} | {r['path']}")
    return 0 if res else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
