#!/usr/bin/env python3
"""Verify candidate npm or PyPI packages against local manifests, registries, and license policy."""

import argparse
import json
from pathlib import Path
import sys
import urllib.error
import urllib.parse
import urllib.request

FORBIDDEN_LICENSES = {"AGPL-3.0", "AGPL-3.0-ONLY", "AGPL-3.0-OR-LATER", "SSPL-1.0", "UNLICENSED"}
REVIEW_LICENSES = {"GPL-2.0", "GPL-3.0", "LGPL-2.1", "LGPL-3.0", "MPL-2.0", "EPL-2.0"}


def fetch_json(url: str) -> tuple[dict | None, str | None]:
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "verify-deps/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return json.loads(resp.read().decode("utf-8")), None
    except urllib.error.HTTPError as err:
        if err.code == 404:
            return None, "404 NOT FOUND (possible hallucination/slopsquatting risk)"
        return None, f"HTTP {err.code}"
    except Exception as exc:
        return None, f"offline/network blocked ({exc})"


def check_npm_registry(pkg: str) -> dict:
    encoded = urllib.parse.quote(pkg, safe="@/")
    data, err = fetch_json(f"https://registry.npmjs.org/{encoded}")
    if err or data is None:
        return {"exists": False if err and "404" in err else None, "error": err}
    latest = data.get("dist-tags", {}).get("latest", "unknown")
    lic = data.get("license", "UNKNOWN")
    created = data.get("time", {}).get("created", "unknown")
    return {"exists": True, "latest": latest, "license": str(lic), "created": created}


def check_pypi_registry(pkg: str) -> dict:
    encoded = urllib.parse.quote(pkg, safe="")
    data, err = fetch_json(f"https://pypi.org/pypi/{encoded}/json")
    if err or data is None:
        return {"exists": False if err and "404" in err else None, "error": err}
    info = data.get("info", {})
    lic = info.get("license_expression") or info.get("license") or "UNKNOWN"
    return {"exists": True, "latest": info.get("version", "unknown"), "license": str(lic)}


def in_local_manifest(pkg: str, ecosystem: str) -> bool:
    if ecosystem == "npm":
        p = Path("package.json")
        if p.exists():
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                return pkg in data.get("dependencies", {}) or pkg in data.get("devDependencies", {})
            except Exception:
                return False
    else:
        for fname in ("pyproject.toml", "requirements.txt"):
            p = Path(fname)
            if p.exists() and pkg.lower() in p.read_text(encoding="utf-8").lower():
                return True
    return False


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify npm or PyPI dependencies against registry & license tiers.")
    parser.add_argument("--ecosystem", choices=("npm", "pypi"), default="npm")
    parser.add_argument("packages", nargs="+")
    args = parser.parse_args()

    exit_code = 0
    for pkg in args.packages:
        local = in_local_manifest(pkg, args.ecosystem)
        info = check_npm_registry(pkg) if args.ecosystem == "npm" else check_pypi_registry(pkg)
        status = "LOCAL" if local else "NEW"
        print(f"[{args.ecosystem.upper()}:{status}] {pkg}: {json.dumps(info)}")
        if info.get("exists") is False:
            print(f"  BLOCK: {pkg} does not exist on {args.ecosystem} registry.")
            exit_code = 1
        elif info.get("exists") is None and not local:
            print(f"  ESCALATE: Cannot verify new package {pkg} offline; require human verification.")
            exit_code = 1
        lic = str(info.get("license", "")).upper().strip()
        if info.get("exists") and (any(f in lic for f in FORBIDDEN_LICENSES) or lic in ("", "UNKNOWN", "NONE")):
            print(f"  BLOCK/ESCALATE: Forbidden or missing license ({lic or 'NONE'}).")
            exit_code = 1
        elif any(r in lic for r in REVIEW_LICENSES):
            print(f"  REVIEW REQUIRED: Tier-2 license ({lic}) requires named owner approval.")
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
