---
name: handoff-protocol
description: Use this skill when passing work from one Agent Company role to another or saving session state in .company/handoffs/ for cross-AI continuity.
---

# Inter-Agent Handoff Protocol

Never dump raw terminal logs or full file contents into a handoff. Keep every handoff packet concise (under 20 lines) using this exact template:

```markdown
## Handoff: <from-role> -> <to-role>
- **Task:** <1-sentence goal>
- **Status:** ready | blocked | needs-review
- **Files Touched:** `<path1>`, `<path2>` (or `none - read-only`)
- **Decisions / Findings:**
  - <key fact or contract decision>
- **Verification:** `<command>` -> `<exact pass/fail summary>`
- **Next Action:** <exact instruction for receiving role>
- **Blockers / Open Questions:** <none or specific blocker>
```

## Cross-AI Continuity Rule
When pausing or switching between Antigravity, Claude Code, and Codex CLI on a multi-step project:
1. Save the latest packet to `.company/handoffs/latest.md`.
2. Update `.company/board.md` with checked/unchecked items.
3. In the next AI tool, start by reading `.company/board.md` and `.company/handoffs/latest.md`.
