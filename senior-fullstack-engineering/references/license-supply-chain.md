# Open-Source License Compliance & SLSA v1.2 Supply-Chain Rules

## Table of Contents
1. Three-Tier License Policy
2. Distribution vs. SaaS Triggers
3. SBOM & SLSA v1.2 Engineering Checks

## 1. Three-Tier License Policy
- **Tier 1 (Allowed):** MIT, Apache-2.0, BSD-2-Clause, BSD-3-Clause, ISC.
  Preserve copyright notices, license text, and Apache-2.0 `NOTICE` files
  (Section 4(d)) in distributed bundles.
- **Tier 2 (Escalate to Named Legal/OSPO Owner):** MPL-2.0, LGPL-2.1/3.0,
  EPL-2.0, GPL-2.0/3.0 in distributed artifacts, custom or dual licenses.
- **Tier 3 (Forbidden Without Written Exception):** AGPL-3.0 (in SaaS/network
  services), SSPL, non-commercial licenses, or missing/unlicensed code.

## 2. Distribution vs. SaaS Triggers
- Pure server-side SaaS triggers AGPL-3.0 source disclosure, not standard GPL.
- Browser JS bundles, mobile/desktop apps, CLI binaries, and published container
  images count as **distribution** and require third-party license notices plus
  full compliance with any bundled copyleft obligations.

## 3. SBOM & SLSA v1.2 Engineering Checks
- **SBOMs:** Prefer **CycloneDX 1.6/1.7 JSON** for security/VEX pipelines and
  **SPDX 2.3/3.0.1** for legal/file-level license review (both satisfy CISA 2026
  Minimum Elements and EU CRA). Always cross-check component counts; an SBOM is
  an inventory, not legal clearance.
- **Install & CI Controls (SLSA v1.2 Build & Source Tracks):**
  - Use frozen lockfile installs (`npm ci`, `pnpm install --frozen-lockfile`).
  - Pin GitHub Actions and container base images to full SHA-256 / 40-char
    commit digests rather than mutable tags (`@v4`, `:latest`).
  - Verify signed build provenance and enforce branch protection + two-party
    review on release branches (SLSA v1.2 Source L3/L4).
