#!/usr/bin/env python3
"""Deterministic git diff guard catching test tampering, dangerous sinks, secrets, and destructive DDL."""

import re
import subprocess
import sys

CHECKS = [
    ("TEST_SKIP_ADDED", re.compile(r"^\+.*\b(it|test|describe)\.(skip|only)\(")),
    ("DANGEROUS_SINK", re.compile(r"^\+.*(dangerouslySetInnerHTML|\beval\(|new Function\(|shell:\s*true)")),
    ("POSSIBLE_SQL_INTERP", re.compile(r"^\+.*(SELECT|INSERT|UPDATE|DELETE)\b.*\$\{", re.IGNORECASE)),
    ("HARDCODED_SECRET", re.compile(r"^\+.*(AKIA[0-9A-Z]{16}|-----BEGIN (RSA |EC )?PRIVATE KEY-----|sk_live_[0-9a-zA-Z]{16,})")),
    ("PII_PAN_LOGGING", re.compile(r"^\+.*(console\.log|logger\.(info|debug|warn|error)).*(password|cvv|cardNumber|ssn|authorization)", re.IGNORECASE)),
    ("DESTRUCTIVE_DDL", re.compile(r"^\+.*\b(DROP\s+COLUMN|DROP\s+TABLE|RENAME\s+COLUMN|ALTER\s+COLUMN.*TYPE)\b", re.IGNORECASE)),
]


def main() -> None:
    diff = subprocess.run(["git", "diff", "HEAD"], capture_output=True, text=True).stdout
    if not diff:
        diff = subprocess.run(["git", "diff"], capture_output=True, text=True).stdout

    findings: list[str] = []
    current_file = ""
    removed_asserts = 0

    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:]
            continue
        if current_file.endswith((".test.ts", ".test.tsx", ".spec.ts", ".test.js")) and line.startswith("-") and not line.startswith("---"):
            if "expect(" in line or "assert" in line:
                removed_asserts += 1
        for label, pattern in CHECKS:
            if pattern.search(line):
                findings.append(f"[{label}] {current_file}: {line[:120]}")

    if removed_asserts:
        findings.append(f"[TEST_ASSERT_REMOVED] {removed_asserts} existing assertion line(s) deleted; verify no reward hacking.")

    if findings:
        print("=== DIFF GUARD FINDINGS ===")
        for item in findings:
            print(" -", item)
        sys.exit(1)

    print("DIFF GUARD PASSED: No flagged patterns detected.")


if __name__ == "__main__":
    main()
