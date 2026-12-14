---
name: context-hygiene
description: Use this skill to match model/reasoning depth to the task, pass direct paths, keep MCP/AGENTS.md lean, preserve decisions before compaction, and cut wasted tokens.
effort: low
allowed-tools: Read, Grep, Glob
---

# Context, Model & Lean-Work Hygiene SOP

1. **Match Compute to Task (Never Default to Max):**
   - **Level 0–1 (routine, reversible, typo/lookup):** Recommend light/fast model + `low` effort.
   - **Level 2–3 (multi-file decisions, scoped feature, tests):** Recommend balanced model + `medium` (or `high` for cross-file design).
   - **Level 4 (auth, migrations, complex planning):** Recommend frontier model + `high`/`xhigh`; reserve `max` only when lower levels fail.
   - Keep **Fast Mode** off for routine background work; enable only when latency matters more than quota.
   - *Platform Honesty:* Main-session `AGENTS.md`, `CLAUDE.md`, and `SKILL.md` **cannot automatically switch** your active chat model — advise the user when to switch. Automatic pinning only works in subagent configs (`.codex/agents/*.toml`, `.claude/agents/*.md`), Antigravity `invoke_subagent(..., Model=...)`, and Claude Code `SKILL.md` `effort`.
2. **Give Direct Paths & Keep the Desk Clean:**
   - Pass exact file paths or `@file` references when known instead of letting the agent search the whole repo blindly; search with `rg`/`grep` before opening files and read only needed line ranges.
   - Keep root `AGENTS.md`/`CLAUDE.md` as a short **router**, keep skills narrow and single-purpose, and disable unused MCP servers/plugins for the current task.
3. **Externalize Critical State Before Compaction:**
   - Chat compaction can drop rejected options, file paths, and rationale. Write decisions, rejected alternatives, modified paths, and next steps to `.company/memory/decisions.md` and `.company/handoffs/latest.md`.
4. **Skip Unreliable Shortcuts:**
   - Do not rely on fixed "% budget" prompt tricks, extreme terse-only prose (file reads and thinking dominate cost, not final output length), or heavy middleware before fixing basic workflow hygiene.
