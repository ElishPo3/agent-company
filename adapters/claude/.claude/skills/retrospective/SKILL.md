---
name: retrospective
description: Use this skill after completing a feature or fixing a non-trivial bug to capture architectural decisions and project pitfalls in .company/memory/ so future AI sessions do not repeat mistakes.
---

# Post-Task Retrospective SOP

After `qa-engineer` and `code-reviewer` sign off:

1. **Record Decisions (`.company/memory/decisions.md`):** Append 2–4 lines if a meaningful library, schema, or architecture choice was made (Date, Decision, Rationale).
2. **Record Pitfalls (`.company/memory/pitfalls.md`):** Append 2–4 lines if you hit a tricky bug, environment quirk, or misleading pattern so no agent wastes tokens hitting it again.
3. **Keep Memory Lean:** Never paste code dumps into memory files; store crisp rules and file pointers only.
