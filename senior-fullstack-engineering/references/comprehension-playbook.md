# Codebase Comprehension Playbook

## Table of Contents
1. Outside-In Vertical Slice Sequence
2. Navigation Tool Routing (Grep vs. LSP vs. Graph)
3. Strict Exclusion List
4. Sub-Agent Delegation Protocol

## 1. Outside-In Vertical Slice Sequence
1. Run `scripts/repo_orient.py` before reading source files.
2. Inspect `package.json`, `tsconfig.json`, CI workflows, and Docker/IaC files to
   compare what builds, tests, and ships.
3. Locate entry points: route tables (`app/`, `pages/`, `routes/`), CLI entries,
   job schedulers, and queue consumers.
4. Trace one real request end-to-end to map architectural layers and seams
   (interfaces, adapters, DI containers, feature flags).
5. Read test directory layout and test names before utility modules.

## 2. Navigation Tool Routing
- **Use `rg`/Grep first for:** exact string literals, error messages, env vars,
  feature flags, YAML/JSON configs, comments, and clean repos.
- **Use LSP (with inline source context) for:** finding all callers of common
  symbols in lexically noisy repos and checking type diagnostics immediately
  after edits.
- **Important:** Semantic references are a strict subset of textual occurrences.
  During renames, run `rg` in addition to LSP to catch config keys, docs, and
  string references.

## 3. Strict Exclusion List
Never load into context: `node_modules/`, `.next/`, `dist/`, `build/`, coverage
reports, vendored binaries, generated ORM/GraphQL clients, or full lockfiles.

## 4. Sub-Agent Delegation Protocol
When a task spans >3 unfamiliar modules, dispatch a read-only sub-agent to trace
call chains and return at most 1,500 tokens listing:
- Relevant file paths and line numbers
- Owning symbols and data types
- Observed invariants and open ambiguities
