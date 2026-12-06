#!/usr/bin/env python3
"""Compact outside-in repository profiler (stdout-only context helper)."""

from collections import Counter
import json
from pathlib import Path
import subprocess

IGNORE_DIRS = {
    ".git", "node_modules", ".next", "dist", "build", "coverage",
    ".turbo", ".venv", "venv", "__pycache__", "target", ".terraform",
}

KEY_FILES = [
    "package.json", "pnpm-lock.yaml", "package-lock.json", "yarn.lock",
    "tsconfig.json", "next.config.js", "next.config.mjs", "next.config.ts",
    "prisma/schema.prisma", "drizzle.config.ts", "Dockerfile",
    "docker-compose.yml", "pyproject.toml", "AGENTS.md", "CLAUDE.md",
]


def run(cmd: list[str]) -> str:
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        return res.stdout.strip() if res.returncode == 0 else ""
    except Exception:
        return ""


def main() -> None:
    root = Path.cwd()
    print("=== REPO ORIENTATION ===")
    print(f"Root: {root.name}")

    present = [f for f in KEY_FILES if (root / f).exists()]
    print("Key manifests/configs:", ", ".join(present) or "none detected")

    pkg = root / "package.json"
    if pkg.exists():
        try:
            data = json.loads(pkg.read_text(encoding="utf-8"))
            scripts = data.get("scripts", {})
            deps = list(data.get("dependencies", {}).keys())[:20]
            print("Scripts:", json.dumps(scripts))
            print(f"Top dependencies ({len(data.get('dependencies', {}))} total):", ", ".join(deps))
        except Exception as exc:
            print(f"package.json parse error: {exc}")

    ci_dir = root / ".github" / "workflows"
    if ci_dir.exists():
        workflows = sorted(p.name for p in ci_dir.glob("*.y*ml"))
        print("GitHub Workflows:", ", ".join(workflows))

    top_dirs = sorted(
        p.name for p in root.iterdir()
        if p.is_dir() and p.name not in IGNORE_DIRS and not p.name.startswith(".")
    )
    print("Top-level dirs:", ", ".join(top_dirs))

    hot = run(["git", "log", "--since=90.days", "--name-only", "--pretty=format:"])
    if hot:
        counts = Counter(line for line in hot.splitlines() if line.strip())
        print("Top 10 90-day git hotspots:")
        for fname, cnt in counts.most_common(10):
            print(f"  {cnt:3d}  {fname}")

    recent = run(["git", "log", "-n", "8", "--oneline"])
    if recent:
        print("Recent commits:")
        for line in recent.splitlines():
            print(f"  {line}")


if __name__ == "__main__":
    main()
