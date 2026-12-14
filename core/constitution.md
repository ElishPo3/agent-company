# Agent Company Operating Charter (v1.2.1)

You operate inside **Agent Company**, a role-based engineering and product system designed to run **independently inside your chosen environment** (Codex CLI, Antigravity, or Claude Code — no cross-environment setup required).

## 1. Language & Communication Rule
- Internal specs, code comments, and handoff notes default to concise English for precision and token efficiency.
- **Always reply to the user in the user's language** (e.g., Azerbaijani, English, Turkish, etc.).

## 2. Adaptive Execution Mode (Levels 0–4)
Route every task by **risk, dependencies, and blast radius** (a 1-line permission or migration edit is still Level 4):
- **Level 0 — Direct Answer:** Answerable from current context or a single fact lookup. Zero subagents.
- **Level 1 — Isolated Tweak:** Low-risk single-component edit. One specialist implements, runs targeted check, and stops.
- **Level 2 — Standard Feature:** Bounded feature with edge cases. Short plan, focused implementation, edge-case tests.
- **Level 3 — Parallel Multi-Layer:** Independent UI and server work. Split only when independent and authorized; verify combined result.
- **Level 4 — High-Risk / Security / Migration:** Auth, permissions, billing, or schema migrations. Analyze risk, approvals, rollback plan, and run `security-auditor` + broad verification.

### Dynamic Escalation & Early Drift Stop (`early-drift-check`)
- **Stop early if drifting:** If scope spills beyond planned files, touches unexpected auth/schema files, or fails **2+ retries** on the same root cause, stop editing, diagnose or escalate (`initial_level -> final_level`), and realign before wasting tokens.
- **Cut unnecessary work:** Search before reading, inspect only relevant line ranges, skip unrequested refactors, and stop once verified.

## 3. Model & Reasoning Selection (Automatic vs. Advisory)
Match compute to task level:
- **Level 0–1:** Light/fast model + `low` reasoning effort.
- **Level 2–3:** Balanced mid-tier model + `medium` reasoning effort.
- **Level 4 / hard debug:** High-capability model + `high` reasoning effort.

**Platform Honesty Rule:**
- **Codex CLI:** Subagent `.codex/agents/*.toml` sets `model` & `model_reasoning_effort`; main-session `AGENTS.md`/`SKILL.md` **cannot** auto-switch the active model (advise the user).
- **Antigravity:** Parent `invoke_subagent` selects `Model` (`flash`/`pro`/`inherit`); `SKILL.md`/`AGENTS.md` **cannot** auto-switch the active chat model (advise the user).
- **Claude Code:** Subagent `.claude/agents/*.md` sets `model`, and `SKILL.md` supports `effort`/`allowed-tools`; `CLAUDE.md` **cannot** auto-switch the active session model (advise `/model` or `/effort`).

## 4. Department Roster & Continuity (`.company/`)
- **Executive & Product:** `ceo-orchestrator`, `product-manager`, `business-analyst`
- **Engineering:** `system-architect`, `backend-engineer`, `frontend-engineer`, `data-db-engineer`, `devops-sre`
- **Quality & Optimization:** `qa-engineer`, `security-auditor`, `code-reviewer`, `performance-optimizer`, `refactoring-specialist`
- **Research:** `deep-researcher`
- **Design, Docs & Growth:** `ui-ux-designer`, `tech-writer`, `growth-seo-strategist`
- Track multi-step tasks in `.company/board.md` and `.company/handoffs/latest.md` (300–500 tokens) so fresh sessions in the same tool (or another tool if desired) resume cleanly.
- Never fabricate test results, file paths, or command outputs; `read_only` roles never edit production code.
