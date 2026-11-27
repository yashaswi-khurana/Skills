# Platform Frontmatter, Tool Permissions, and Install Paths

## Table of Contents

- [1. Core AgentSkills.io Frontmatter Specification](#1-core-agentskillsio-frontmatter-specification)
- [2. Cross-Platform Frontmatter Extensions](#2-cross-platform-frontmatter-extensions)
- [3. Least-Privilege `allowed-tools` Syntax](#3-least-privilege-allowed-tools-syntax)
- [4. High-Risk Gating and Context Isolation](#4-high-risk-gating-and-context-isolation)
- [5. Cloud and API Upload Constraints](#5-cloud-and-api-upload-constraints)
- [6. Canonical Install Paths and Discovery Precedence](#6-canonical-install-paths-and-discovery-precedence)

## 1. Core AgentSkills.io Frontmatter Specification

Only six top-level YAML keys belong to the open AgentSkills.io specification. Using only these keys guarantees portability across `skills-ref`, Claude.ai, the Claude API, Claude Code, OpenCode, Codex, Cursor, and GitHub Copilot.

| Field | Required | Constraints |
| :--- | :--- | :--- |
| `name` | Yes | 1–64 chars; regex `^[a-z0-9]+(-[a-z0-9]+)*$`; must match parent folder name; no XML tags; no reserved words (`anthropic`, `claude`). |
| `description` | Yes | 1–1,024 chars; non-empty single string (avoid YAML block scalars for cloud uploaders); third person; states what + when + when not; no XML tags. |
| `license` | No | Short SPDX license identifier (e.g., `MIT`, `Apache-2.0`) or bundled license filename. |
| `compatibility` | No | 1–500 chars; brief environment requirements (runtimes, CLI binaries, OS, network access). Omit if none. |
| `metadata` | No | Flat map of string keys to string values (`author`, `owner`, `category`, `version`). Quote numeric-looking strings such as `"1.0.0"`. |
| `allowed-tools` | No | Pre-approved tool list (defined as an experimental space-separated string in the core spec; Claude Code accepts space-separated, comma-separated, or YAML list; ignored by Codex). |

## 2. Cross-Platform Frontmatter Extensions

Only add platform-specific top-level keys when the user explicitly targets that harness. Strict validators (`skills-ref`, Claude.ai, Claude API) reject unrecognized top-level keys.

| Field | Supported Harnesses | Purpose and Caveats |
| :--- | :--- | :--- |
| `disable-model-invocation` | Claude Code, OpenCode, Cursor, Copilot | Boolean (`true`). Prevents autonomous model invocation; user must invoke explicitly. In Claude Code, removes description from default context. |
| `user-invocable` | Claude Code | Boolean (`false`). Hides skill from slash-command menu; background reference callable only by the model. |
| `disallowed-tools` | Claude Code | Removes listed tools while the skill is active (cannot remove `EndConversation` while other tools remain). |
| `context` | Claude Code, Copilot | Set `context: fork` to run in an isolated subagent context. Requires explicit actionable steps in `SKILL.md`. |
| `agent` | Claude Code | Subagent type when `context: fork` is set (`Explore`, `Plan`, `general-purpose`). |
| `background` | Claude Code | Applies with `context: fork` (defaults to `true`); set `false` to block the turn until completion and retain full tools. |
| `model` / `effort` | Claude Code | Overrides model (`inherit`, `sonnet`, `opus`, `haiku`) or reasoning effort (`low`, `medium`, `high`, `xhigh`, `max`) for the turn or forked subagent. |
| `paths` | Claude Code, Cursor | Glob patterns scoping automatic activation to matching files. |
| `hooks` | Claude Code | Registers skill-scoped lifecycle hooks (such as `PreToolUse` / `PostToolUse`). |
| `argument-hint` / `when_to_use` / `shell` | Claude Code | Autocomplete argument hint, extra trigger text, or `bash`/`powershell` shell selector. |
| `metadata.opencode/autoinvoke` | OpenCode | Set `"false"` inside `metadata:` to hide from auto-discovery (takes precedence over `disable-model-invocation` in OpenCode). |

For Codex implicit-invocation gating, keep `SKILL.md` strictly portable and document the sidecar policy (`agents/openai.yaml` with `policy.allow_implicit_invocation: false`).

## 3. Least-Privilege `allowed-tools` Syntax

Grant only the exact tools required by the skill's procedure. Never grant unrestricted `Bash` or `Bash(*)` when a specific command pattern suffices.

- **Exact built-in Claude Code tool names:** `Read`, `Write`, `Edit`, `Glob`, `Grep`, `Bash`, `PowerShell`, `WebFetch`, `WebSearch`, `AskUserQuestion`, `Agent`, `LSP`, `NotebookEdit`, `Skill`.
- **Command scoping syntax:** Put the wildcard `*` after the subcommand (e.g., `Bash(python3 scripts/validate_skill.py *)`, `Bash(git status *)`, `Bash(npm test *)`).
- **Path and domain scoping:** Use `Read(./docs/**)`, `Edit(./src/**)`, or `WebFetch(domain:example.com)`. Note that `Edit(*)` and `Write(*)` restrict pre-approval to working directories, whereas bare `Edit`/`Write` extend outside working directories.
- **String formatting:** The open spec shows space-separated tokens (e.g., `Bash(git:*) Read`), while Claude Code accepts space-separated strings, comma-separated strings, or YAML lists. Use comma-separated strings whenever command specifiers contain spaces so both single-string validators and Claude Code parse them unambiguously.
- **Grant lifecycle:** In Claude Code, `allowed-tools` pre-approval applies only during the invoking turn and clears on the user's next message.

## 4. High-Risk Gating and Context Isolation

- **Destructive or production skills** (deployments, migrations, ticket/message posting, deletions): Set `disable-model-invocation: true` on supporting harnesses, require an explicit User Verification Gate in `SKILL.md`, and use deterministic low-freedom scripts with dry-run or backup flags.
- **Heavy, self-contained analysis skills** whose steps do not depend on prior chat history: Consider `context: fork` on Claude Code/Copilot. Warn users that edits made by a background forked skill sit outside main session `/rewind` checkpoints and require Git revert.

## 5. Cloud and API Upload Constraints

When authoring for **Claude.ai** or the **Claude API**:

- **Frontmatter whitelist:** Only the 6 core spec keys are allowed; use plain inline strings (avoid YAML block scalars `|` or `>` when targeting cloud uploaders).
- **Bundle format and size:** Directory containing top-level `SKILL.md` (packaged as `.zip` or uploaded via SDK `files_from_dir` / `ant apply`); maximum **30 MB uncompressed**.
- **Request limits:** Maximum **20 skills per API request** in the `container.skills` array; requires the `code_execution` tool.
- **Sandbox runtime:** Claude API skills execute with **no network access** and **no runtime package installation**; scripts must rely on pre-installed packages or Python stdlib.
- **No cross-surface sync:** Skills do not sync automatically between Claude.ai, the Claude API, and local Claude Code filesystems. Maintain Git as the single source of truth and pin explicit skill version IDs (`skver_...`) in production API requests rather than `latest`.

## 6. Canonical Install Paths and Discovery Precedence

| Harness | Project-Local Path | Global / User Path | Notes & Precedence |
| :--- | :--- | :--- | :--- |
| **Portable / Multi-Agent** | `.agents/skills/<name>/SKILL.md` | `~/.agents/skills/<name>/SKILL.md` | Widest shared project path across Codex, OpenCode, Cursor, Copilot, and compliant clients; standard convention overrides user-level with project-level skills. |
| **Claude Code** | `.claude/skills/<name>/SKILL.md` | `~/.claude/skills/<name>/SKILL.md` | Resolves Enterprise/managed, personal, project, plugin, and legacy `.claude/commands/` locations; a project root skill replaces a bundled skill of the same name. |
| **OpenCode** | `.opencode/skills/<name>/SKILL.md` | `~/.config/opencode/skills/<name>/SKILL.md` | Also reads `.claude/skills/` and `.agents/skills/`; higher precedence goes to `.opencode/skills/` and explicit config entries. Run `opencode reload` after adding new folders. |
| **OpenAI Codex** | `.agents/skills/<name>/SKILL.md` | `~/.agents/skills/<name>/SKILL.md` | Walks up from working directory to repo root; admin path `/etc/codex/skills/`. |
| **Cursor** | `.cursor/skills/<name>/SKILL.md` | `~/.cursor/skills/<name>/SKILL.md` | Also discovers `.agents/skills/` and fallback `.claude/skills/`. |
| **GitHub Copilot (VS Code)** | `.github/skills/<name>/SKILL.md` | `~/.copilot/skills/<name>/SKILL.md` | Also discovers `.agents/skills/` and `.claude/skills/`. |
| **Claude.ai** | Upload `<name>.zip` | Claude.ai Skills settings | Requires code execution enabled; manual upload per account or workspace. |
| **Claude API** | Upload via `/v1/skills` | Workspace-scoped via Skills API | Pin explicit version ID (`skver_...`) in production rather than `latest`. |
