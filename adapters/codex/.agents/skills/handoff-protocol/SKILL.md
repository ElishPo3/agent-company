---
name: handoff-protocol
description: Use this skill when passing work between Agent Company roles or saving a 300-500 token cross-AI handoff packet in .company/handoffs/latest.md.
---

# Inter-Agent & Cross-AI Handoff Protocol

Target **300–500 tokens** for the brief handoff note. If critical details exceed that budget, summarize the decision and point to the exact file path.

```markdown
## Handoff: <from-role> -> <to-role>
- **Goal:** <1-sentence objective>
- **Level:** <initial_level> -> <final_level> (reason if escalated)
- **Acceptance Criteria:** <concise pass criteria or spec path>
- **Last Decision Rationale:** <why the chosen approach was picked>
- **Modified Files:** `<path1>`, `<path2>` (or `none - read-only`)
- **Known Issue:** <expected failing test or open bug>
- **Test Command:** `<exact command>` -> `<observed result>`
- **Next Action:** <exact next step for receiving agent>
- **Reference Files:** `<spec/log paths if extra context needed>`
```

## Cross-AI Continuity Rule
Save the latest packet to `.company/handoffs/latest.md` and update `.company/board.md` so Antigravity, Claude Code, or Codex CLI can resume without extra human explanation.
