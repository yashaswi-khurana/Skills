#!/usr/bin/env python3
"""Verify read-only safety, extract top-level CTE dependency graph, and flag SQL anti-patterns."""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

MUTATING_KEYWORDS = {
    "INSERT", "UPDATE", "DELETE", "MERGE", "DROP",
    "ALTER", "TRUNCATE", "CREATE", "GRANT", "REVOKE",
}


def strip_comments_and_strings(sql: str) -> str:
    """Replace comments and single-quoted strings with spaces while preserving line positions."""
    out: List[str] = []
    i, n = 0, len(sql)
    while i < n:
        ch = sql[i]
        if ch == "-" and i + 1 < n and sql[i + 1] == "-":
            while i < n and sql[i] != "\n":
                out.append(" ")
                i += 1
        elif ch == "/" and i + 1 < n and sql[i + 1] == "*":
            out.extend([" ", " "])
            i += 2
            while i < n and not (sql[i] == "*" and i + 1 < n and sql[i + 1] == "/"):
                out.append("\n" if sql[i] == "\n" else " ")
                i += 1
            if i < n:
                out.extend([" ", " "])
                i += 2
        elif ch == "'":
            out.append(" ")
            i += 1
            while i < n:
                if sql[i] == "'" and i + 1 < n and sql[i + 1] == "'":
                    out.extend([" ", " "])
                    i += 2
                elif sql[i] == "'":
                    out.append(" ")
                    i += 1
                    break
                else:
                    out.append("\n" if sql[i] == "\n" else " ")
                    i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def check_read_only(cleaned: str) -> Dict:
    found = [
        kw for kw in sorted(MUTATING_KEYWORDS)
        if re.search(rf"\b{kw}\b", cleaned, re.IGNORECASE)
    ]
    return {"is_read_only": len(found) == 0, "mutating_keywords_found": found}


def extract_ctes(sql: str, cleaned: str) -> Tuple[List[Dict], str, str]:
    """Parse top-level WITH CTEs using a parenthesis-balanced scanner."""
    m = re.match(r"\s*WITH\s+(?:RECURSIVE\s+)?", cleaned, re.IGNORECASE)
    if not m:
        return [], sql.strip(), cleaned.strip()

    is_recursive_with = bool(re.match(r"\s*WITH\s+RECURSIVE\b", cleaned, re.IGNORECASE))
    pos = m.end()
    n = len(cleaned)
    ctes: List[Dict] = []

    while pos < n:
        cte_hdr = re.match(
            r'(\s*)([A-Za-z_"`\[][A-Za-z0-9_"`\]$]*)\s*(?:\([^)]*\))?\s+AS\s+(?:(?:NOT\s+)?MATERIALIZED\s+)?\(',
            cleaned[pos:],
            re.IGNORECASE,
        )
        if not cte_hdr:
            break

        ws_len = len(cte_hdr.group(1))
        raw_name = cte_hdr.group(2).strip('"`[]')
        cte_start_idx = pos + ws_len
        body_start = pos + cte_hdr.end()

        depth, i = 1, body_start
        while i < n and depth > 0:
            if cleaned[i] == "(":
                depth += 1
            elif cleaned[i] == ")":
                depth -= 1
            i += 1

        if depth != 0:
            raise ValueError(f"Unbalanced parentheses while parsing CTE '{raw_name}'.")

        body_end = i - 1
        start_line = sql[:cte_start_idx].count("\n") + 1
        end_line = sql[:i].count("\n") + 1
        body_sql = sql[body_start:body_end].strip()
        body_clean = cleaned[body_start:body_end]

        ctes.append({
            "name": raw_name,
            "start_line": start_line,
            "end_line": end_line,
            "line_count": end_line - start_line + 1,
            "est_tokens": max(1, len(body_sql) // 4),
            "is_recursive_with": is_recursive_with,
            "body_sql": body_sql,
            "body_clean": body_clean,
        })

        pos = i
        comma = re.match(r"\s*,", cleaned[pos:])
        if comma:
            pos += comma.end()
        else:
            break

    main_query_sql = sql[pos:].strip()
    main_query_clean = cleaned[pos:]
    cte_set = {c["name"].lower() for c in ctes}

    for idx, cte in enumerate(ctes):
        pat = re.compile(
            rf"\b(?:FROM|JOIN)\s+[`\"\[]?{re.escape(cte['name'])}[`\"\]]?\b",
            re.IGNORECASE,
        )
        ref_count = len(pat.findall(main_query_clean))
        self_ref = len(pat.findall(cte["body_clean"]))
        for downstream in ctes[idx + 1:]:
            ref_count += len(pat.findall(downstream["body_clean"]))

        refs = re.findall(r'\b(?:FROM|JOIN)\s+([A-Za-z0-9_."`\[\]-]+)', cte["body_clean"], re.IGNORECASE)
        upstream_ctes = sorted({
            r.strip('"`[]')
            for r in refs
            if r.strip('"`[]').lower() in cte_set and r.strip('"`[]').lower() != cte["name"].lower()
        })
        base_tables = sorted({
            r.strip('"`[]')
            for r in refs
            if r.strip('"`[]').lower() not in cte_set
            and r.upper() not in {"UNNEST", "LATERAL", "TABLE", "VALUES"}
        })

        flags: List[str] = []
        if re.search(r"\bSELECT\s+\*", cte["body_clean"], re.IGNORECASE):
            flags.append("SELECT_STAR: blocks column pruning and widens intermediate buffers/spills")
        if re.search(r"\bLIKE\s+'%", cte["body_sql"], re.IGNORECASE):
            flags.append("LEADING_WILDCARD_LIKE: disables standard B-tree index seeks")
        if re.search(r"\bNOT\s+IN\s*\(\s*SELECT\b", cte["body_clean"], re.IGNORECASE):
            flags.append("NOT_IN_SUBQUERY: NULL-handling trap and weaker anti-join plan; verify NOT EXISTS")
        if re.search(r"\bUNION\b(?!\s+ALL\b)", cte["body_clean"], re.IGNORECASE):
            flags.append("UNION_DISTINCT: forces sort/hash deduplication; verify if UNION ALL is valid")
        if re.search(
            r"\bWHERE\b[\s\S]{0,120}\b(?:LOWER|UPPER|DATE|DATE_TRUNC|CAST|COALESCE|EXTRACT)\s*\(",
            cte["body_clean"],
            re.IGNORECASE,
        ):
            flags.append("NON_SARGABLE_PREDICATE: function on column in WHERE may disable index/partition pruning")
        if self_ref > 0 and not re.search(r"\b(?:depth|level|lvl)\s*<", cte["body_clean"], re.IGNORECASE):
            flags.append("RECURSIVE_NO_DEPTH_GUARD: add explicit recursion depth limit and cycle detection")

        cte["downstream_ref_count"] = ref_count
        cte["is_self_recursive"] = self_ref > 0
        cte["upstream_ctes"] = upstream_ctes
        cte["base_tables"] = base_tables
        cte["flags"] = flags
        del cte["body_clean"]

    return ctes, main_query_sql, main_query_clean


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect read-only safety and chunk massive SQL CTEs.")
    parser.add_argument("--input", required=True, help="SQL file path, or '-' for stdin.")
    parser.add_argument("--include-sql", action="store_true", help="Include raw CTE body SQL in JSON output.")
    parser.add_argument("--cte", help="Extract a single CTE by name along with its upstream dependencies.")
    parser.add_argument("--format", choices=["json", "summary"], default="json")
    args = parser.parse_args()

    sql = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
    cleaned = strip_comments_and_strings(sql)
    ro = check_read_only(cleaned)
    ctes, main_sql, main_clean = extract_ctes(sql, cleaned)

    all_base_tables = sorted({
        t for c in ctes for t in c["base_tables"]
    } | {
        r.strip('"`[]')
        for r in re.findall(r'\b(?:FROM|JOIN)\s+([A-Za-z0-9_."`\[\]-]+)', main_clean, re.IGNORECASE)
        if r.strip('"`[]').lower() not in {c["name"].lower() for c in ctes}
        and r.upper() not in {"UNNEST", "LATERAL", "TABLE", "VALUES"}
    })

    if args.cte:
        target = next((c for c in ctes if c["name"].lower() == args.cte.lower()), None)
        if not target:
            sys.stderr.write(f"Error: CTE '{args.cte}' not found.\n")
            return 1
        print(json.dumps(target, indent=2))
        return 0

    output_ctes = [
        c if args.include_sql else {k: v for k, v in c.items() if k != "body_sql"}
        for c in ctes
    ]
    report = {
        "total_lines": sql.count("\n") + 1,
        "est_total_tokens": max(1, len(sql) // 4),
        "read_only_check": ro,
        "base_tables": all_base_tables,
        "cte_count": len(ctes),
        "multi_referenced_ctes": [c["name"] for c in ctes if c["downstream_ref_count"] >= 2],
        "ctes": output_ctes,
        "main_query_est_tokens": max(1, len(main_sql) // 4),
    }

    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print(f"Lines: {report['total_lines']} | Est Tokens: {report['est_total_tokens']} | Read-Only: {ro['is_read_only']}")
        print(f"Base Tables: {', '.join(all_base_tables) or 'None detected'}")
        for c in output_ctes:
            print(
                f"  - {c['name']} (L{c['start_line']}-L{c['end_line']}, ~{c['est_tokens']} tok, "
                f"refs={c['downstream_ref_count']}): {len(c['flags'])} flag(s)"
            )
            for f in c["flags"]:
                print(f"      * {f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
