#!/usr/bin/env python3
"""Inspect commit rationale, ownership concentration, and co-changed files."""

from collections import Counter
import subprocess
import sys


def run(cmd: list[str]) -> str:
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
    return res.stdout.strip() if res.returncode == 0 else ""


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: git_archaeology.py <relative-file-path>")
        sys.exit(2)

    target = sys.argv[1]
    print(f"=== GIT ARCHAEOLOGY: {target} ===")

    log = run(["git", "log", "-n", "10", "--date=short", "--pretty=format:%h %ad %an | %s", "--", target])
    print("Recent history:")
    print(log or "  No git history found.")

    blame = run(["git", "blame", "-w", "-M", "-C", "--line-porcelain", target])
    authors = Counter(
        line.removeprefix("author ")
        for line in blame.splitlines()
        if line.startswith("author ")
    )
    total = sum(authors.values())
    if total:
        top_author, top_lines = authors.most_common(1)[0]
        share = (top_lines / total) * 100.0
        print(f"Surviving lines: {total} | Primary author: {top_author} ({share:.1f}%)")
        if share >= 90.0:
            print("WARNING: High ownership concentration (>90%) - check for knowledge silo.")

    hashes = run(["git", "log", "-n", "25", "--pretty=format:%H", "--", target]).splitlines()
    co = Counter()
    for h in hashes:
        files = run(["git", "show", "--pretty=format:", "--name-only", h]).splitlines()
        for f in files:
            if f.strip() and f != target:
                co[f] += 1
    if co:
        print("Top temporally coupled files (changed in same commits):")
        for fname, cnt in co.most_common(8):
            print(f"  {cnt:2d}  {fname}")


if __name__ == "__main__":
    main()
