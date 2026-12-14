---
name: switch-ai
description: Use this skill when hitting a rate or 5-hour usage limit, or before switching from one AI platform (Codex, Claude Code, Antigravity) to another mid-task so zero context is lost.
---

# Cross-AI Switch & Continuity SOP

When you are about to switch platforms (e.g., Codex CLI -> Claude Code or Antigravity):

1. **Snapshot State:** Summarize current task status, exact modified files, failing/passing verification commands, and the single next concrete step.
2. **Write Continuity Files:**
   - Update `.company/board.md` checkboxes (`In Progress` vs `Done`).
   - Write `.company/handoffs/latest.md` (via `python scripts/company.py handoff ...` if available, or directly using `handoff-protocol`).
   - Record any newly discovered quirk in `.company/memory/pitfalls.md`.
3. **Resume Cleanly on Target AI:** In the next AI platform, open a fresh session and instruct:
   *"Read `.company/project-profile.md`, `.company/board.md`, and `.company/handoffs/latest.md`, then continue from Next Action."*
