---
name: security-gate
description: Use this skill before merging or deploying changes touching authentication, authorization, payments, user input, file uploads, or external APIs.
---

# Pre-Release Security Gate

`security-auditor` runs this checklist (read-only) and reports ranked findings:

1. **Auth & Access Control:** Every protected route verifies authentication AND object-level authorization (no IDOR).
2. **Input & Query Safety:** All external inputs are validated; SQL uses parameterized queries; shell/HTML/path inputs are sanitized against injection and traversal.
3. **Secrets & Config:** Zero hardcoded keys/tokens; `.env` is gitignored; CORS, cookies (`HttpOnly`, `Secure`), and rate limits are properly scoped.
4. **Error Hygiene:** Stack traces and internal DB errors are never leaked in client responses.
5. **Dependencies:** Flag newly added unpinned or known-vulnerable packages.

**Gate Rule:** Any `CRITICAL` or `HIGH` finding blocks release until fixed by the owning engineer and re-verified.
