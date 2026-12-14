---
name: spec-to-delivery
description: Use this skill when building a full feature from scratch through the Agent Company pipeline from PRD to verified release.
---

# Spec-to-Delivery Pipeline

1. **Discovery (`deep-researcher` + `product-manager`):** Inspect existing repo patterns first, then lock a short PRD in `.company/specs/<feature>-prd.md` with numbered acceptance criteria.
2. **Contract Design (`system-architect` + `ui-ux-designer`):** Lock API schemas, DB schema changes, and UI states (loading/empty/error) before parallel coding starts.
3. **Implementation (`data-db-engineer`, `backend-engineer`, `frontend-engineer`):** Build strictly to the locked contract. Avoid modifying unrelated code.
4. **Verification (`qa-engineer`):** Write tests covering every acceptance criterion and run the test/build suite after final edits.
5. **Review Gates (`code-reviewer` + `security-auditor`):** Fix all blocking issues, re-run tests after fixes, then update docs via `tech-writer` if user-facing behavior changed.
