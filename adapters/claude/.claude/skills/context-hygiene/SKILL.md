---
name: context-hygiene
description: Use this skill to match model/reasoning depth to the task, cut unnecessary file reads and rework, and protect token/usage limits within your current environment.
effort: low
allowed-tools: Read, Grep, Glob
---

# Context, Model & Lean-Work Hygiene SOP

1. **Match Compute to Task (Know What Is Automatic vs. Advisory):**
   - **Level 0–1 (lookup, typo, localized UI tweak):** Recommend light/fast model + `low` reasoning effort.
   - **Level 2–3 (scoped feature, bug fix, multi-file work):** Recommend balanced mid-tier model + `medium` reasoning effort.
   - **Level 4 (auth, permissions, migrations, hard architecture/debugging):** Recommend high-capability model + `high` reasoning effort.
   - *Important:* Main-session `AGENTS.md`, `CLAUDE.md`, and `SKILL.md` files **do not automatically switch** your active chat model; advise the user when a switch saves quota or prevents errors. Automatic pinning only happens in subagent configs (`.codex/agents/*.toml`, `.claude/agents/*.md`) or Antigravity `invoke_subagent(..., Model=...)`, and Claude Code `SKILL.md` `effort`.
2. **Eliminate Unnecessary Work:**
   - Search with `rg` / `grep` / `glob` before opening files; read only the target line range.
   - Do not refactor unrelated code, re-read unchanged files, or run full-repo sweeps for a 1-file verified fix.
   - Stop as soon as acceptance criteria and affected checks pass.
3. **Reset Cleanly Between Epics:**
   - Save state in `.company/board.md` / `.company/handoffs/latest.md` and start a fresh session for unrelated tasks.
