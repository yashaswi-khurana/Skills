#!/usr/bin/env python3
"""Four-gate validator for dual-readable Markdown plans and Mermaid blocks."""
import re
import shutil
import subprocess
import sys
from pathlib import Path


def validate_file(md_path: Path) -> list[str]:
    errors: list[str] = []
    text = md_path.read_text(encoding="utf-8")
    if not text.endswith("\n") or text.endswith("\n\n"):
        errors.append("Gate 1 (MD047): File must end with a single newline.")

    lines = text.splitlines()
    idx = 0
    if lines and lines[0].strip() == "---":
        end_idx = None
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                end_idx = i
                break
        if end_idx is None:
            errors.append("Gate 1: Unclosed YAML frontmatter.")
        else:
            idx = end_idx + 1

    while idx < len(lines) and not lines[idx].strip():
        idx += 1

    if idx >= len(lines) or not re.match(r"^# [^#]", lines[idx]):
        errors.append("Gate 1 (MD041): Expected '# H1' immediately after frontmatter.")

    h1_count = sum(1 for l in lines if re.match(r"^# [^#]", l))
    if h1_count != 1:
        errors.append(f"Gate 1 (MD025): Expected exactly 1 H1, found {h1_count}.")

    # Gate 1 & 3: Fence & Mermaid static checks
    in_fence = False
    fence_char = ""
    fence_len = 0
    fence_lang = ""
    mermaid_lines: list[str] = []
    mermaid_start = 0

    for line_no, line in enumerate(lines, start=1):
        if "\t" in line:
            errors.append(f"Gate 1 (MD010) line {line_no}: Hard tab found.")
        m = re.match(r"^(`{3,}|~{3,})(.*)$", line)
        if not in_fence:
            if m:
                in_fence = True
                fence_char = m.group(1)[0]
                fence_len = len(m.group(1))
                fence_lang = m.group(2).strip()
                if not fence_lang:
                    errors.append(f"Gate 1 (MD040) line {line_no}: Missing fence language.")
                if fence_lang == "mermaid":
                    mermaid_lines = []
                    mermaid_start = line_no + 1
        else:
            close_m = re.match(r"^(`{3,}|~{3,})\s*$", line)
            if close_m and close_m.group(1)[0] == fence_char and len(close_m.group(1)) >= fence_len:
                if fence_lang == "mermaid":
                    errors.extend(_check_mermaid_block(mermaid_lines, mermaid_start))
                in_fence = False
                fence_char = ""
                fence_len = 0
                fence_lang = ""
            elif fence_lang == "mermaid":
                mermaid_lines.append(line)

    if in_fence:
        errors.append("Gate 1: Unclosed code fence at EOF.")

    # Gate 2: markdownlint-cli2 if installed
    if shutil.which("markdownlint-cli2"):
        res = subprocess.run(
            ["markdownlint-cli2", str(md_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode != 0:
            errors.append(f"Gate 2 (markdownlint-cli2):\n{res.stdout.strip()}\n{res.stderr.strip()}".strip())

    # Gate 3: mmdlint if npx is available
    if shutil.which("npx") and any("```mermaid" in l for l in lines):
        res = subprocess.run(
            ["npx", "--yes", "@sysid/mmdlint", str(md_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode != 0:
            errors.append(f"Gate 3 (mmdlint):\n{res.stdout.strip()}\n{res.stderr.strip()}".strip())

    # Gate 4: Task dependency check
    task_ids = set(re.findall(r"\bT-\d+(?:\.\d+)?\b", text))
    for line_no, line in enumerate(lines, start=1):
        if line.startswith("|") and "T-" in line:
            for dep in re.findall(r"\bT-\d+(?:\.\d+)?\b", line):
                if dep not in task_ids:
                    errors.append(f"Gate 4 line {line_no}: Dangling task reference {dep}.")

    return errors


def _check_mermaid_block(m_lines: list[str], start_line: int) -> list[str]:
    errs: list[str] = []
    non_empty = [(start_line + i, l) for i, l in enumerate(m_lines) if l.strip()]
    if not non_empty:
        return [f"Gate 3 line {start_line}: Empty mermaid block."]
    first_no, first_line = non_empty[0]
    first_tok = first_line.strip().split()[0]
    if "-beta" in first_tok or first_tok == "C4Context":
        errs.append(f"Gate 3 line {first_no}: Non-portable diagram type '{first_tok}'.")
    for lno, l in non_empty:
        s = l.strip()
        if s.startswith("%%") and ("{" in s or "}" in s):
            errs.append(f"Gate 3 line {lno}: Curly braces inside %% comment.")
        if any(ch in s for ch in ("“", "”", "‘", "’")):
            errs.append(f"Gate 3 line {lno}: Curly quotes found in Mermaid block.")
        if "\\n" in s and "`" not in s:
            errs.append(f"Gate 3 line {lno}: Literal \\n in non-markdown Mermaid string.")
    return errs


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: validate_plan.py <path/to/plan.md>", file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    if not path.exists():
        print(f"File not found: {path}", file=sys.stderr)
        return 2
    errs = validate_file(path)
    if errs:
        for e in errs:
            print(e, file=sys.stderr)
        return 1
    print(f"PASS: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
