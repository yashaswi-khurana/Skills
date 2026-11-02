#!/usr/bin/env python3
"""Lint a skill folder. Usage: python validate_skill.py <skill-dir>
Prints a short report; exit 0 = no errors, 1 = errors found."""
import re, sys
from pathlib import Path

def main(path):
    root = Path(path)
    md = root / "SKILL.md"
    errors, warns = [], []
    if not md.is_file():
        print("ERROR: SKILL.md not found"); return 1
    text = md.read_text(encoding="utf-8")
    lines = text.splitlines()

    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        print("ERROR: missing YAML frontmatter"); return 1
    fm = {}
    for ln in m.group(1).splitlines():
        if ":" in ln and not ln.startswith(" "):
            k, v = ln.split(":", 1); fm[k.strip()] = v.strip()

    name = fm.get("name", "")
    desc = fm.get("description", "")
    if not name: errors.append("frontmatter: name missing")
    elif not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
        errors.append(f"name '{name}' must be lowercase-hyphen slug")
    elif name != root.resolve().name:
        warns.append(f"folder '{root.resolve().name}' != name '{name}'")
    if not desc: errors.append("frontmatter: description missing")
    else:
        wc = len(desc.split())
        if wc > 150: warns.append(f"description is {wc} words; aim for ~100 or fewer")
        if wc < 20: warns.append("description very short; add triggers and anti-triggers")
        if not re.search(r"\b(use when|use whenever|trigger|invoke)\b", desc, re.I):
            warns.append("description lacks explicit trigger wording ('Use when...')")
        if not re.search(r"\b(do not|don't|not for|never)\b", desc, re.I):
            warns.append("description lacks an anti-trigger ('Do NOT use for...')")

    body = text[m.end():]
    if len(lines) > 500: errors.append(f"SKILL.md has {len(lines)} lines (max 500); move detail to references/")
    low = body.lower()
    for label, pat in [("When NOT to use / anti-triggers", r"when not to use|do not use|anti-trigger"),
                       ("verification / definition of done", r"verif|definition of done"),
                       ("output contract", r"output contract|output format"),
                       ("missing-input stop rule", r"missing|stop and ask|ask the user|halt")]:
        if not re.search(pat, low): warns.append(f"body lacks section/idea: {label}")
    if re.search(r"<[^>\n]*(your|TODO|placeholder)[^>\n]*>|TODO", body):
        warns.append("unfilled template placeholders or TODO present")

    for ref in re.findall(r"(?:references|scripts|assets)/[\w./-]+", body):
        ref = ref.rstrip(".,)`")
        if not (root / ref).exists() and "<" not in ref:
            errors.append(f"referenced path not found: {ref}")
    refdir = root / "references"
    if refdir.is_dir():
        for f in refdir.glob("*.md"):
            t = f.read_text(encoding="utf-8")
            if len(t.splitlines()) > 300 and not re.search(r"contents", t[:600], re.I):
                warns.append(f"{f.name} is over 300 lines without a table of contents")

    print(f"Skill: {name or '?'} | lines: {len(lines)} | desc words: {len(desc.split())}")
    for e in errors: print("ERROR:", e)
    for w in warns: print("WARN: ", w)
    if not errors and not warns: print("OK: no issues found")
    return 1 if errors else 0

if __name__ == "__main__":
    if len(sys.argv) != 2: print(__doc__); sys.exit(2)
    sys.exit(main(sys.argv[1]))
