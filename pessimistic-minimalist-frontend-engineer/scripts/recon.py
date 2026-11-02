#!/usr/bin/env python3
"""Summarize a frontend repo's tooling in ~30 lines. Usage: recon.py [dir]
Exit 0 = package.json found, 2 = none found (not a JS project root; ask the user).
Stdlib only; never runs git, node, or package managers."""
import json, re, sys
from pathlib import Path

LOCKFILES = {"pnpm-lock.yaml": "pnpm", "yarn.lock": "yarn", "package-lock.json": "npm",
             "bun.lockb": "bun", "bun.lock": "bun"}
GROUPS = {
    "framework": ["next", "react", "react-dom", "vue", "nuxt", "svelte", "@sveltejs/kit", "@angular/core", "astro", "vite", "@remix-run/react"],
    "styling": ["tailwindcss", "styled-components", "@emotion/react", "sass", "@vanilla-extract/css", "@mui/material", "@chakra-ui/react", "@radix-ui/react-slot"],
    "validation": ["zod", "valibot", "yup", "ajv", "io-ts", "arktype"],
    "data": ["@tanstack/react-query", "swr", "axios", "@apollo/client", "@trpc/client", "redux", "@reduxjs/toolkit", "zustand", "jotai"],
    "test": ["vitest", "jest", "@playwright/test", "cypress", "@testing-library/react", "@testing-library/user-event", "msw", "jest-axe", "@axe-core/playwright"],
}
CONFIGS = ["tsconfig.json", "eslint.config.js", "eslint.config.mjs", "eslint.config.ts", ".eslintrc", ".eslintrc.json", ".eslintrc.js",
           ".prettierrc", ".prettierrc.json", "prettier.config.js", "biome.json", "biome.jsonc", ".stylelintrc", ".browserslistrc",
           "vitest.config.ts", "jest.config.js", "jest.config.ts", "playwright.config.ts", "next.config.js", "next.config.mjs",
           "next.config.ts", "vite.config.ts", "tailwind.config.js", "tailwind.config.ts", "pnpm-workspace.yaml", "turbo.json", "nx.json"]
SCRIPT_RE = re.compile(r"type|tsc|lint|format|test|build|e2e|check", re.I)


def main():
    start = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    root = next((p for p in [start, *start.parents] if (p / "package.json").is_file()), None)
    if root is None:
        print(f"NO package.json found at or above {start}"); return 2
    try:
        pkg = json.loads((root / "package.json").read_text(encoding="utf-8"))
    except ValueError as e:
        print(f"ERROR: package.json unparsable: {e}"); return 2
    deps = {**pkg.get("devDependencies", {}), **pkg.get("dependencies", {})}
    print(f"root: {root}")
    locks = [v + f" ({k})" for k, v in LOCKFILES.items() if (root / k).exists()]
    print(f"package manager: {pkg.get('packageManager') or 'unpinned'} | lockfiles: {', '.join(locks) or 'none'}"
          + ("  <-- MULTIPLE LOCKFILES, ask which is canonical" if len(locks) > 1 else ""))
    if pkg.get("engines"): print(f"engines: {pkg['engines']}")
    if "typescript" in deps: print(f"typescript: {deps['typescript']}")
    for label, names in GROUPS.items():
        found = [f"{n}@{deps[n]}" for n in names if n in deps]
        print(f"{label}: {', '.join(found) or 'none detected'}")
    ts = root / "tsconfig.json"
    if ts.is_file():
        m = re.search(r'"strict"\s*:\s*(true|false)', ts.read_text(encoding="utf-8", errors="replace"))
        print(f"tsconfig strict: {m.group(1) if m else 'not set in tsconfig.json (may be inherited)'}")
    print("configs: " + (", ".join(c for c in CONFIGS if (root / c).exists()) or "none"))
    if pkg.get("workspaces"): print("monorepo: package.json workspaces present")
    scripts = {k: v for k, v in pkg.get("scripts", {}).items() if SCRIPT_RE.search(k)}
    print("scripts:" + ("" if scripts else " none relevant"))
    for k, v in scripts.items(): print(f"  {k}: {v}")
    print(f"git repo: {'yes' if (root / '.git').exists() else 'no .git here'} | node_modules: {'present' if (root / 'node_modules').is_dir() else 'ABSENT (checks cannot run until installed)'}")
    plan = root / "docs" / "engineering" / "plan.md"
    print(f"existing plan: {plan if plan.exists() else 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
