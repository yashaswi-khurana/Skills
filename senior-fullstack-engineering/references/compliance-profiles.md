# Modular Compliance Profiles & Human Sign-Off Boundaries

## Table of Contents
1. Unified Engineering High-Watermark
2. Regime-Specific Engineering Controls (GDPR/CCPA, SOC 2, HIPAA, PCI DSS v4.0.1)
3. Mandatory Human / Legal / Assessor Sign-Off Matrix

## 1. Unified Engineering High-Watermark
When multiple regimes apply, default to the strictest technical baseline:
- Unique federated identities (SSO/SCIM), MFA (phishing-resistant for admins),
  15-minute idle timeout on sensitive/admin sessions.
- TLS 1.2+ in transit; AES-256/KMS at rest + field-level encryption for
  restricted classes; strict key separation.
- Append-only, tamper-evident audit logs (`actor`, `action`, `resource`,
  `timestamp`, `source`) retained 12 months (3 months hot) with automated TTL
  disposal and zero raw secrets/PAN/ePHI in log bodies.
- Synthetic/anonymized data only in dev/QA sandboxes.

## 2. Regime-Specific Controls
- **GDPR (EU 2016/679) & CCPA/CPRA:** Collect minimum justified fields (Art. 5);
  implement granular opt-in consent logging (no pre-checked boxes) and easy
  withdrawal; build Access, Rectification, Erasure, and CCPA Opt-Out pipelines
  propagating downstream; apply storage TTLs to IPs/user IDs in auth logs
  (Art. 5(1)(e)). Treat pseudonymized/masked data as still personal data.
- **SOC 2 (AICPA TSC):** Enforce CC6.1-CC6.3 RBAC/deprovisioning, documented
  change control, tamper-evident audit trails, and cryptographic disposal
  matching declared company retention policies.
- **HIPAA (45 CFR Part 164):** Apply minimum-necessary role-based masking on
  ePHI; log all ePHI reads/writes immutably; block ePHI transmission to any
  analytics, logging, or LLM vendor lacking a confirmed BAA; maintain integrity
  checksums.
- **PCI DSS v4.0.1 (mandatory Mar 31, 2025):** NEVER store Sensitive
  Authentication Data (CVV, PIN, full track) after authorization even encrypted.
  Use PSP tokenization so app databases, caches, CloudWatch logs, and AI prompts
  never receive raw PAN. If PAN must be stored, render unreadable via keyed
  hash/token/strong crypto (disk encryption alone is insufficient, Req 3.5.1.2).

## 3. Mandatory Human / Legal / Assessor Sign-Off Matrix
Stop and require explicit written sign-off from the named human owner for:
- **DPO / Legal:** GDPR lawful basis, Legitimate Interest balancing, DPIAs,
  cross-border transfer safeguards, DPAs, HIPAA BAAs.
- **QSA / Security Lead:** PCI DSS CDE scope boundaries and tokenization
  out-of-scope rulings; OWASP A06 threat models and A09 alerting validation.
- **Compliance / Engineering Owner:** SOC 2 policy retention values, 6-month
  access reviews, and any security control exception.
