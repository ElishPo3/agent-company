---
name: switch-ai
description: Use this skill when hitting a rate/5-hour limit or switching between Codex, Claude Code, and Antigravity mid-task with a 300-500 token structured handoff.
---

# Cross-AI Switch & Continuity SOP

When switching platforms (e.g., Codex -> Claude Code or Antigravity):

1. **Snapshot Verified State:** Preserve existing files, expected failing acceptance test, and exact test command.
2. **Write 300–500 Token Handoff:** Update `.company/board.md` and write `.company/handoffs/latest.md` (via `python scripts/company.py handoff ...` or `handoff-protocol`) including Goal, Acceptance Criteria, Decision Rationale, Modified Files, Known Issue, Test Command, Next Action, and Reference Files.
3. **Resume Prompt:** In the target AI, start a fresh session with:
   *"Read `.company/handoffs/latest.md` and the referenced files, preserve prior work, and continue from Next Action until all acceptance and regression tests pass."*
