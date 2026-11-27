#!/usr/bin/env python3
"""Deterministic validator for Agent Skills directories.

Validates YAML frontmatter, naming conventions, platform key whitelists,
SKILL.md line limits, required structural sections, inline and footnote-style
relative links (one level deep), reference TOC rules, secret/path hygiene,
and error-suppression rules.

Requirements:
    - Python >= 3.9 (standard library only)
    - Optional: PyYAML >= 6.0 (auto-detected; stdlib fallback used if absent)

Exit codes:
    0 - Skill passed validation (0 errors; warnings may still be emitted)
    1 - Skill failed validation (one or more errors found)
    2 - CLI usage or I/O error
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

# --- Documented Constants ---
MIN_NAME_LEN = 1  # AgentSkills.io minimum name length
MAX_NAME_LEN = 64  # AgentSkills.io maximum name length
MAX_DESC_LEN = 1024  # AgentSkills.io maximum description length
MAX_COMPAT_LEN = 500  # AgentSkills.io maximum compatibility note length
MAX_SKILL_MD_LINES = 500  # Hard line ceiling for progressive disclosure
RECOMMENDED_SKILL_MD_LINES = 300  # Soft line target for lean orchestrators
REF_TOC_LINE_THRESHOLD = 100  # Reference files exceeding this require a TOC
TOC_SEARCH_WINDOW_LINES = 35  # Top lines inspected for a Table of Contents

NAME_REGEX = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
XML_TAG_REGEX = re.compile(r"<[a-zA-Z/][^>]*>")
RESERVED_NAME_TOKENS = ("anthropic", "claude")

# Six core top-level keys defined by the open AgentSkills.io specification.
CORE_ALLOWED_KEYS = frozenset(
    {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
)

# Platform-specific top-level YAML frontmatter key allowlists.
PLATFORM_ALLOWED_KEYS: dict[str, frozenset[str]] = {
    "portable": CORE_ALLOWED_KEYS,
    "claude-api": CORE_ALLOWED_KEYS,
    "claude-ai": CORE_ALLOWED_KEYS,
    "codex": CORE_ALLOWED_KEYS,
    "claude-code": CORE_ALLOWED_KEYS
    | frozenset(
        {
            "disallowed-tools",
            "disable-model-invocation",
            "user-invocable",
            "context",
            "agent",
            "background",
            "model",
            "effort",
            "hooks",
            "paths",
            "argument-hint",
            "when_to_use",
            "shell",
        }
    ),
    "opencode": CORE_ALLOWED_KEYS | frozenset({"disable-model-invocation"}),
    "cursor": CORE_ALLOWED_KEYS | frozenset({"disable-model-invocation", "paths"}),
    "copilot": CORE_ALLOWED_KEYS | frozenset({"disable-model-invocation", "context"}),
}

# Patterns that must never appear in published skill files.
SECRET_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"), "Potential API secret key (sk-...)"),
    (re.compile(r"\bghp_[A-Za-z0-9]{30,}\b"), "Potential GitHub token (ghp_...)"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "Potential AWS Access Key ID (AKIA...)"),
    (
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
        "Embedded private key block",
    ),
)

ABS_PATH_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(r"(?<![A-Za-z0-9_])/(?:Users|home)/[A-Za-z0-9._-]+/"),
        "Machine-specific Unix home path",
    ),
    (
        re.compile(r"\b[A-Za-z]:\\(?:Users|Program Files|Windows)\\"),
        "Machine-specific Windows path",
    ),
)

TIME_SENSITIVE_PATTERN = re.compile(
    r"\b(?:before|after|since|until|as of|prior to|starting in)\s+20[2-3][0-9]\b",
    re.IGNORECASE,
)

# Detects shell stderr discarding without embedding the literal redirection token.
STDERR_NULL_PATTERN = re.compile(r"2>\s*/dev/" + r"null")
MD_LINK_PATTERN = re.compile(r"(?<!\!)\[[^\]]+\]\(([^)#\s]+)(?:#[^)\s]*)?\)")
MD_REF_LINK_DEF_PATTERN = re.compile(
    r"^\s*\[[^\]]+\]:\s*<?([^>\s#]+)(?:#[^\s>]*)?>?", re.MULTILINE
)
FIRST_SECOND_PERSON_START = re.compile(r"^(?:I|We|You|My|Our|Your)\b", re.IGNORECASE)
UNSCOPED_BASH_PATTERN = re.compile(r"(?:^|[\s,])Bash(?:\(\*\))?(?:$|[\s,])")
SCANNED_EXTENSIONS = frozenset(
    {".md", ".py", ".sh", ".js", ".ts", ".json", ".yaml", ".yml", ".txt"}
)


def _extract_markdown_targets(text: str) -> list[str]:
    """Return both inline and footnote-style Markdown link targets."""
    return MD_LINK_PATTERN.findall(text) + MD_REF_LINK_DEF_PATTERN.findall(text)


def _parse_yaml_stdlib(fm_lines: list[str]) -> tuple[dict[str, Any] | None, list[str]]:
    """Parse a clean subset of YAML frontmatter without third-party dependencies."""
    data: dict[str, Any] = {}
    errors: list[str] = []
    current_key: str | None = None
    block_mode: str | None = None
    block_lines: list[str] = []
    nested_map: dict[str, Any] | None = None

    def flush_block() -> None:
        nonlocal block_mode, block_lines
        if block_mode is not None and current_key is not None:
            sep = " " if block_mode == ">" else "\n"
            data[current_key] = sep.join(block_lines).strip()
        block_mode = None
        block_lines = []

    for line in fm_lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            if block_mode is not None:
                block_lines.append("")
            continue

        is_indented = line.startswith(" ") or line.startswith("\t")
        if block_mode is not None:
            if is_indented:
                block_lines.append(stripped)
                continue
            flush_block()

        if nested_map is not None:
            if is_indented:
                if ":" in stripped:
                    nk, nv = stripped.split(":", 1)
                    nested_map[nk.strip()] = nv.strip().strip("\"'")
                continue
            nested_map = None

        if ":" not in line:
            errors.append(f"Malformed frontmatter line (missing ':'): {line}")
            continue

        key, raw_val = line.split(":", 1)
        key = key.strip()
        val = raw_val.strip()
        current_key = key

        if val in (">", ">-", "|", "|-"):
            block_mode = val[0]
            block_lines = []
        elif val == "":
            nested_map = {}
            data[key] = nested_map
        elif val.startswith("[") and val.endswith("]"):
            # Preserve YAML flow sequences as Python lists so string fields reject them.
            items = [item.strip().strip("\"'") for item in val[1:-1].split(",") if item.strip()]
            data[key] = items
        elif val.lower() in ("true", "false"):
            data[key] = val.lower() == "true"
        elif (val.startswith('"') and val.endswith('"')) or (
            val.startswith("'") and val.endswith("'")
        ):
            data[key] = val[1:-1]
        else:
            data[key] = val

    flush_block()
    return (None if errors else data), errors


def parse_frontmatter(raw_text: str) -> tuple[dict[str, Any] | None, str, list[str]]:
    """Extract and parse YAML frontmatter and Markdown body from SKILL.md."""
    if raw_text.startswith("\ufeff"):
        return (
            None,
            "",
            ["SKILL.md starts with a UTF-8 BOM; save as plain UTF-8 without BOM."],
        )

    lines = raw_text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, "", ["SKILL.md must start with '---' YAML frontmatter on line 1."]

    end_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break

    if end_idx is None:
        return None, "", ["Missing closing '---' YAML frontmatter delimiter."]

    fm_lines = lines[1:end_idx]
    fm_text = "\n".join(fm_lines)
    body_text = "\n".join(lines[end_idx + 1 :])

    try:
        import yaml  # type: ignore[import-not-found]

        parsed = yaml.safe_load(fm_text)
        if not isinstance(parsed, dict):
            return None, body_text, ["YAML frontmatter must parse to a key-value mapping."]
        return parsed, body_text, []
    except ImportError:
        parsed, parse_errs = _parse_yaml_stdlib(fm_lines)
        return parsed, body_text, parse_errs
    except Exception as exc:  # noqa: BLE001
        return None, body_text, [f"Invalid YAML frontmatter: {exc}"]


def validate_skill(skill_dir: Path, platform: str) -> tuple[list[str], list[str]]:
    """Validate a skill directory and return (errors, warnings)."""
    errors: list[str] = []
    warnings: list[str] = []

    if not skill_dir.exists() or not skill_dir.is_dir():
        return [f"Skill directory not found: {skill_dir}"], warnings

    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        for child in skill_dir.iterdir():
            if child.name.lower() == "skill.md" and child.name != "SKILL.md":
                errors.append(
                    f"Found '{child.name}' instead of exact uppercase 'SKILL.md'."
                )
        if not errors:
            errors.append("Missing required file 'SKILL.md' at skill root.")
        return errors, warnings

    raw_text = skill_md.read_text(encoding="utf-8")
    fm, body, parse_errors = parse_frontmatter(raw_text)
    errors.extend(parse_errors)
    if fm is None:
        return errors, warnings

    # 1. Name field and directory match
    name = fm.get("name")
    if not isinstance(name, str) or not name.strip():
        errors.append("Frontmatter 'name' is required and must be a non-empty string.")
    else:
        if not (MIN_NAME_LEN <= len(name) <= MAX_NAME_LEN):
            errors.append(
                f"'name' length ({len(name)}) must be between {MIN_NAME_LEN} and {MAX_NAME_LEN}."
            )
        if not NAME_REGEX.match(name):
            errors.append(
                f"'name' ('{name}') must match lowercase kebab-case regex ^[a-z0-9]+(-[a-z0-9]+)*$."
            )
        if name != skill_dir.name:
            errors.append(
                f"Folder name '{skill_dir.name}' must match frontmatter name '{name}'."
            )
        if XML_TAG_REGEX.search(name):
            errors.append("'name' must not contain XML tags.")
        name_tokens = set(name.split("-"))
        for reserved in RESERVED_NAME_TOKENS:
            if reserved in name_tokens:
                errors.append(
                    f"'name' contains reserved word '{reserved}' (rejected by Claude.ai/Claude API)."
                )

    # 2. Description field
    desc = fm.get("description")
    if not isinstance(desc, str) or not desc.strip():
        errors.append(
            "Frontmatter 'description' must be a non-empty string (check for unquoted YAML lists)."
        )
    else:
        if len(desc) > MAX_DESC_LEN:
            errors.append(
                f"'description' length ({len(desc)}) exceeds maximum {MAX_DESC_LEN} characters."
            )
        if XML_TAG_REGEX.search(desc):
            errors.append("'description' must not contain XML tags.")
        if FIRST_SECOND_PERSON_START.search(desc.strip()):
            warnings.append("'description' should be written in third person.")
        desc_lower = desc.lower()
        if not any(kw in desc_lower for kw in ("use when", "use whenever", "trigger")):
            warnings.append(
                "'description' should explicitly state when to trigger ('Use when...' / 'Use whenever...')."
            )
        if not any(kw in desc_lower for kw in ("do not use", "don't use", "not for")):
            warnings.append(
                "'description' should include a negative boundary ('Do not use for...')."
            )

    # 3. Platform-allowed keys and optional field types
    allowed_keys = PLATFORM_ALLOWED_KEYS[platform]
    unknown_keys = sorted(set(fm.keys()) - allowed_keys)
    if unknown_keys:
        errors.append(
            f"Unsupported top-level frontmatter key(s) for platform '{platform}': "
            f"{', '.join(unknown_keys)}. Move custom keys under 'metadata:'."
        )

    compat = fm.get("compatibility")
    if compat is not None and (not isinstance(compat, str) or len(compat) > MAX_COMPAT_LEN):
        errors.append(
            f"'compatibility' must be a string of at most {MAX_COMPAT_LEN} characters."
        )

    metadata = fm.get("metadata")
    if metadata is not None:
        if not isinstance(metadata, dict) or not all(
            isinstance(k, str) and isinstance(v, str) for k, v in metadata.items()
        ):
            errors.append("'metadata' must be a flat map of string keys to string values.")

    allowed_tools = fm.get("allowed-tools")
    if isinstance(allowed_tools, str) and UNSCOPED_BASH_PATTERN.search(allowed_tools):
        warnings.append(
            "'allowed-tools' grants unscoped Bash; scope to specific commands like Bash(python3 scripts/...)."
        )

    # 4. Line budget and required orchestrator sections
    total_lines = len(raw_text.splitlines())
    if total_lines > MAX_SKILL_MD_LINES:
        errors.append(
            f"SKILL.md has {total_lines} lines (hard limit {MAX_SKILL_MD_LINES}). Offload detail to references/."
        )
    elif total_lines > RECOMMENDED_SKILL_MD_LINES:
        warnings.append(
            f"SKILL.md has {total_lines} lines (recommended <= {RECOMMENDED_SKILL_MD_LINES})."
        )

    body_lower = body.lower()
    for heading in ("## inputs", "## procedure", "## outputs", "## gotchas"):
        if heading not in body_lower:
            warnings.append(f"SKILL.md is missing recommended section '{heading}'.")
    if "stop and ask" not in body_lower:
        warnings.append("SKILL.md Inputs section should include an explicit 'STOP AND ASK' rule.")

    # 5. Relative links in SKILL.md (forward slashes, existence, no traversal)
    resolved_root = skill_dir.resolve()
    for target in _extract_markdown_targets(body):
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        if "\\" in target:
            errors.append(f"Backslash in relative link '{target}'; use forward slashes.")
        if target.startswith("/") or target.startswith("~"):
            errors.append(f"Absolute path in link '{target}'; use relative paths.")
            continue
        resolved_target = (skill_dir / target).resolve()
        try:
            resolved_target.relative_to(resolved_root)
        except ValueError:
            errors.append(f"Link '{target}' escapes the skill directory.")
            continue
        if not resolved_target.exists():
            errors.append(f"Broken relative link in SKILL.md: '{target}'.")

    # 6. Reference files: TOC check (>100 lines) and one-level-deep enforcement
    ref_dir = skill_dir / "references"
    if ref_dir.is_dir():
        for ref_file in sorted(ref_dir.glob("*.md")):
            ref_text = ref_file.read_text(encoding="utf-8")
            ref_lines = ref_text.splitlines()
            if len(ref_lines) > REF_TOC_LINE_THRESHOLD:
                header_slice = "\n".join(ref_lines[:TOC_SEARCH_WINDOW_LINES]).lower()
                if "table of contents" not in header_slice and "## contents" not in header_slice:
                    errors.append(
                        f"'references/{ref_file.name}' is {len(ref_lines)} lines (>{REF_TOC_LINE_THRESHOLD}) "
                        "and requires a Table of Contents near the top."
                    )
            for ref_link in _extract_markdown_targets(ref_text):
                if ref_link.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                if ref_link.endswith(".md"):
                    errors.append(
                        f"Nested Markdown link '{ref_link}' in 'references/{ref_file.name}'. "
                        "Keep links one level deep from SKILL.md."
                    )

    # 7. Hygiene scan across all text files in the skill folder
    for path in sorted(skill_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in SCANNED_EXTENSIONS:
            continue
        rel = path.relative_to(skill_dir).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        for pat, label in SECRET_PATTERNS:
            if pat.search(text):
                errors.append(f"{label} detected in '{rel}'.")
        for pat, label in ABS_PATH_PATTERNS:
            if pat.search(text):
                errors.append(f"{label} detected in '{rel}'.")
        if path.suffix.lower() == ".md" and TIME_SENSITIVE_PATTERN.search(text):
            warnings.append(f"Time-sensitive year phrasing detected in '{rel}'.")
        if STDERR_NULL_PATTERN.search(text):
            errors.append(f"Stderr suppression detected in '{rel}'. Never hide errors.")

    return errors, warnings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate an Agent Skill folder against AgentSkills.io and platform rules."
    )
    parser.add_argument("skill_dir", type=Path, help="Path to the skill directory.")
    parser.add_argument(
        "--platform",
        choices=sorted(PLATFORM_ALLOWED_KEYS.keys()),
        default="portable",
        help="Target harness profile for frontmatter validation (default: portable).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit validation report as structured JSON.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        errors, warnings = validate_skill(args.skill_dir, args.platform)
    except OSError as exc:
        print(f"I/O error validating '{args.skill_dir}': {exc}", file=sys.stderr)
        return 2

    passed = len(errors) == 0
    if args.json:
        payload = {
            "skill_dir": str(args.skill_dir),
            "platform": args.platform,
            "passed": passed,
            "errors": errors,
            "warnings": warnings,
        }
        print(json.dumps(payload, indent=2))
    else:
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {args.skill_dir} (platform={args.platform})")
        for err in errors:
            print(f"  ERROR: {err}")
        for warn in warnings:
            print(f"  WARN:  {warn}")
        if passed and not warnings:
            print("  All deterministic checks passed with 0 errors and 0 warnings.")

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
