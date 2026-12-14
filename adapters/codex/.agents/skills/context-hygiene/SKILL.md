---
name: context-hygiene
description: Use this skill to prevent token bloat, preserve 5-hour/weekly plan limits, and keep agent sessions fast and focused across Antigravity, Claude Code, and Codex CLI.
---

# Context & Token Hygiene SOP

1. **Search Before Reading:** Use targeted `rg` / `grep` / `glob` searches to find exact line ranges before opening files. Read only needed line ranges, not entire large files.
2. **Match Reasoning Tier to Task:** Use `light` / `low` agents (`deep-researcher`, `tech-writer`, `growth-seo-strategist`) for lookup and docs; reserve `high` reasoning for `system-architect`, `security-auditor`, and `performance-optimizer`.
3. **Compact Handoffs:** Pass concise file paths + line numbers + summaries between agents instead of pasting large logs or code blocks.
4. **Reset Between Epics:** Once a task is verified and recorded in `.company/board.md` and `.company/handoffs/latest.md`, start a fresh session for the next unrelated task.
