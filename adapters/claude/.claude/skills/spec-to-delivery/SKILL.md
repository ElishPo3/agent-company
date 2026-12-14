---
name: spec-to-delivery
description: Use this skill when building a full feature from scratch through the Agent Company pipeline from PRD to verified release.
---

# Spec-to-Delivery Pipeline

1. **Discovery (`deep-researcher` + `product-manager`):** Inspect existing repo patterns using exact paths first, then lock a short PRD in `.company/specs/<feature>-prd.md` with numbered acceptance criteria.
2. **Contract Design (`system-architect` + `ui-ux-designer`):** Lock API schemas, DB schema changes, and UI states before coding starts. Externalize key decisions and rejected options in `.company/memory/decisions.md` so compaction never loses rationale.
3. **Implementation ("Brain & Hands" for Large Level 3+ Work):**
   - For small/medium tasks (Level 1–2), keep execution with a single specialist — never spin up a multi-agent team for a 5-minute task.
   - For genuinely parallelizable Level 3+ slices, let high-tier `system-architect` / `ceo-orchestrator` define contracts and criteria ("Brain"), dispatch bounded slices to economical specialists ("Hands"), and verify consistency centrally.
4. **Verification (`qa-engineer`):** Write tests covering every acceptance criterion and run the test/build suite after final edits.
5. **Review Gates (`code-reviewer` + `security-auditor`):** Fix all blocking issues, re-run tests after fixes, then update docs via `tech-writer` if user-facing behavior changed.
