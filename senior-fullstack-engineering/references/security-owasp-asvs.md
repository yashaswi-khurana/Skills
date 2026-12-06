# Security Rules: OWASP Top 10:2025, ASVS 5.0.0 & 2025 CWE Top 25

## Table of Contents
1. Authn, Sessions & Access Control (A01, A07, ASVS V6-V10)
2. Injection, Files & Deserialization (A05, A08, ASVS V1/V5)
3. SSRF, Crypto & Configuration (A01, A02, A04, ASVS V11-V13)
4. Logging, Alerting & Exceptional Conditions (A09, A10, ASVS V16)

## 1. Authn, Sessions & Access Control
- **DO:** Use proven auth libraries/IdPs; hash passwords with Argon2id/scrypt/
  PBKDF2-HMAC-SHA-512; validate JWT `iss`, `aud`, `exp`, `scope`; enforce
  server-side deny-by-default RBAC/ABAC and tenant/owner scoping on every query
  (blocks CWE-862, CWE-863, CWE-639 BOLA/IDOR, CWE-306).
- **DON'T:** Trust client-supplied `userId`/`orgId`/`role`; rely on frontend
  route guards; ship default credentials; skip logout invalidation.

## 2. Injection, Files & Deserialization
- **DO:** Use parameterized queries (CWE-89); rely on context-aware escaping +
  strict CSP (CWE-79); pass subprocess args as arrays with `shell: false`
  (CWE-78 — #1 KEV); enforce strict Zod allow-lists to prevent mass assignment
  (CWE-915); canonicalize file paths and check prefix containment (CWE-22);
  verify upload magic bytes + size limits and serve from isolated storage
  (CWE-434); enforce `SameSite` + CSRF tokens on cookie auth (CWE-352).
- **DON'T:** Interpolate input into SQL/shell/`eval`/`dangerouslySetInnerHTML`;
  spread raw `req.body` into ORM writes; deserialize untrusted binary/YAML
  objects (CWE-502).

## 3. SSRF, Crypto & Configuration
- **DO:** Allow-list `https:` + hostnames for server-side fetches; resolve DNS
  and block loopback, RFC1918, link-local, and AWS IMDS (`169.254.169.254`)
  before connecting and on every redirect (CWE-918). Enforce TLS 1.2+ + HSTS,
  KMS/Secrets Manager for secrets, `Cache-Control: no-store` on sensitive
  responses, and crypto-grade randomness (`crypto.randomBytes`).
- **DON'T:** Fetch arbitrary user URLs; commit secrets; use MD5/SHA-1 for
  passwords or `Math.random()` for tokens; pair `CORS: *` with `credentials: true`.

## 4. Logging, Alerting & Exceptional Conditions (OWASP A09 & A10:2025)
- **DO:** Log auth failures, authz denials, and validation failures with
  correlation IDs and log-injection encoding; fail closed on every exception;
  return generic error envelopes to clients.
- **DON'T:** Leak stack traces or internal metadata (CWE-200); log tokens,
  passwords, PII, ePHI, or PAN/CVV; silently fall back to permissive defaults on
  caught errors.
