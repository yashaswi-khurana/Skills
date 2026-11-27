#!/usr/bin/env python3
"""Deterministically redact PII and literal values from SQL queries and EXPLAIN plans."""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict

PII_PATTERNS = [
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("SSN", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("UUID", re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")),
    ("IPV4", re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\b")),
    ("CC", re.compile(r"\b(?:\d[ -]*?){13,19}\b")),
    ("TOKEN", re.compile(r"\b(?:sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|Bearer\s+[A-Za-z0-9._-]{20,})\b")),
]

ISO_DATE_RX = re.compile(
    r"\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)?"
)

PREDICATE_LINE_RX = re.compile(
    r"^(\s*(?:Filter|Index Cond|Recheck Cond|Join Filter|One-Time Filter|Hash Cond|Merge Cond|filter_condition)\s*:)(.*)$",
    re.IGNORECASE | re.MULTILINE,
)


class DeterministicRedactor:
    """Replaces sensitive literals with consistent placeholders across SQL and plans."""

    def __init__(self, preserve_dates: bool = True, redact_large_numbers: bool = True):
        self.preserve_dates = preserve_dates
        self.redact_large_numbers = redact_large_numbers
        self.maps: Dict[str, Dict[str, str]] = {}
        self.counts: Dict[str, int] = {}

    def _token(self, kind: str, raw: str) -> str:
        bucket = self.maps.setdefault(kind, {})
        if raw not in bucket:
            idx = self.counts.get(kind, 0) + 1
            self.counts[kind] = idx
            bucket[raw] = f"<{kind}_{idx}>"
        return bucket[raw]

    def _replace_quoted(self, match: re.Match) -> str:
        inner = match.group(1)
        if self.preserve_dates and ISO_DATE_RX.fullmatch(inner):
            return match.group(0)
        for kind, rx in PII_PATTERNS:
            if rx.fullmatch(inner):
                return f"'{self._token(kind, inner)}'"
        return f"'{self._token('STR', inner)}'"

    def _scrub_pii(self, text: str) -> str:
        out = text
        for kind, rx in PII_PATTERNS:
            out = rx.sub(lambda m, k=kind: self._token(k, m.group(0)), out)
        return out

    def sanitize_sql(self, sql: str, strip_comments: bool = True) -> str:
        out = sql
        if strip_comments:
            out = re.sub(r"/\*[\s\S]*?\*/", "/* <COMMENT_REDACTED> */", out)
            out = re.sub(r"--[^\n]*", "-- <COMMENT_REDACTED>", out)

        out = re.sub(r"'((?:''|[^'])*)'", self._replace_quoted, out)
        out = self._scrub_pii(out)

        if self.redact_large_numbers:
            out = re.sub(
                r"(?<![A-Za-z0-9_])\d{5,}(?![A-Za-z0-9_])",
                lambda m: self._token("NUM", m.group(0)),
                out,
            )
        return out

    def sanitize_plan(self, plan_text: str) -> str:
        out = re.sub(r"'((?:''|[^'])*)'", self._replace_quoted, plan_text)
        out = re.sub(
            r'(ConstValue|ScalarString)="([^"]*)"',
            lambda m: f'{m.group(1)}="{self._token("VAL", m.group(2))}"',
            out,
        )
        out = self._scrub_pii(out)

        def scrub_pred_line(match: re.Match) -> str:
            prefix, body = match.group(1), match.group(2)
            if self.redact_large_numbers:
                body = re.sub(
                    r"(?<![A-Za-z0-9_])\d{5,}(?![A-Za-z0-9_])",
                    lambda nm: self._token("NUM", nm.group(0)),
                    body,
                )
            return prefix + body

        return PREDICATE_LINE_RX.sub(scrub_pred_line, out)


def main() -> int:
    parser = argparse.ArgumentParser(description="Redact PII and literals from SQL or EXPLAIN output.")
    parser.add_argument("--mode", choices=["sql", "plan"], required=True, help="Input type.")
    parser.add_argument("--input", required=True, help="Input file path, or '-' for stdin.")
    parser.add_argument("--output", help="Optional output file path (defaults to stdout).")
    parser.add_argument("--keep-comments", action="store_true", help="Do not redact SQL comments.")
    parser.add_argument("--keep-numbers", action="store_true", help="Do not redact 5+ digit numeric literals.")
    parser.add_argument("--redact-dates", action="store_true", help="Also redact ISO date/timestamp literals.")
    parser.add_argument("--stats", action="store_true", help="Print redaction counts to stderr as JSON.")
    args = parser.parse_args()

    raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
    redactor = DeterministicRedactor(
        preserve_dates=not args.redact_dates,
        redact_large_numbers=not args.keep_numbers,
    )
    sanitized = (
        redactor.sanitize_sql(raw, strip_comments=not args.keep_comments)
        if args.mode == "sql"
        else redactor.sanitize_plan(raw)
    )

    if args.output:
        Path(args.output).write_text(sanitized, encoding="utf-8")
    else:
        sys.stdout.write(sanitized)

    if args.stats:
        sys.stderr.write(json.dumps({"redacted_counts": redactor.counts}, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
