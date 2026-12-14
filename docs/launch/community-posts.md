# Community Share Drafts (Rule-Checked — Drafts Only, Do Not Auto-Post)

## Community Rules Audit (Checked 2026-12-14)

| Community | Current Rule Summary | Action |
| :--- | :--- | :--- |
| **`r/ChatGPTCoding`** (Codex/AI coding) | Standalone showcase posts on the main feed require either prior mod approval (for tools *for* AI coding) or posting in the **Weekly Self-Promotion / Project Feedback Thread** with affiliation disclosed + technical context ("delete-the-link" educational test). | **Draft prepared** for Weekly Thread / educational write-up (discloses author). |
| **OpenAI Developer Showcase** | Official intake form requires tech stack, coding agents used, specific OpenAI capabilities, build process, and public GitHub URL. | **Draft notes prepared** matching form fields. |
| **`r/ClaudeCode` / `r/ClaudeAI`** | Strict anti-promo / anti-wrapper rules. Standalone posts must be text-first detailed technical breakdowns (workflow, learnings, limitations), zero referral/affiliate links, zero hype. | **Draft prepared** as a technical breakdown of `.claude/agents/*.md` + `effort` + `.company/` state. |
| **Antigravity Community (Google AI Developers Forum / `awesome-google-antigravity-plugins` / Discord)** | Requires `plugin.json` repo, valid local manifest (`agy plugin validate` / schema compliance), clear permission boundaries, and `/` slash-command usage. | **Draft prepared** with exact plugin components & safety hooks disclosure. |
| **`r/opensource`** | Unsolicited "Hey check out my GitHub repo" drops without standalone community discussion or established subreddit participation are frequently removed as self-promotion spam. | **SKIPPED — NO DRAFT GENERATED** (avoid violating community anti-spam norms). |

---

## 1. Codex / `r/ChatGPTCoding` Draft (Weekly Project Feedback Thread or Text-First Post)

**Title / Header:** `[Author] Open-source compiler for Codex AGENTS.md, .codex/agents/*.toml, and git worktree file claims`

Hey everyone — I'm the author of `agent-company` (MIT, Python stdlib only), and wanted to share a pattern I've been refining for Codex CLI workflows and get feedback.

**The problem I kept running into:**
1. Writing long `AGENTS.md` files bloats every new session's starting context.
2. Sending trivial tasks to a heavy multi-agent setup wastes weekly/5-hour limits, while letting two parallel worktrees touch the same file causes painful merge conflicts.

**What I built (works standalone in Codex with `.codex/` + `.agents/skills/`):**
- **Compact router `AGENTS.md` + 17 `.codex/agents/*.toml` profiles:** Read-only/lookup roles (`deep-researcher`, `tech-writer`) pin `model = "gpt-5-codex"` and `model_reasoning_effort = "low"`; architecture and security roles (`system-architect`, `security-auditor`) pin `model = "gpt-5.3-codex"` and `model_reasoning_effort = "high"`. (Note: main-session `AGENTS.md` and `SKILL.md` only *advise* model/effort; automatic pinning only works inside `.codex/agents/*.toml` or `config.toml`.)
- **Adaptive Levels 0–4 (`scripts/company.py dispatch`):** Maps questions to 0 subagents, isolated tweaks to 1 specialist, and permission/migration changes (even 1-line edits) to Level 4 with `security-auditor`. Note: `dispatch` is a local planner CLI — it outputs the recommended pipeline, not auto-execution.
- **Worktree claims (`scripts/worktree_mgr.py`):** Tracks claimed files in `.company/claims.json` with a TTL so parallel branches can't claim overlapping files, recovers stale locks on crashes, and aborts merges cleanly on conflict without losing either branch.

**Honest caveat:** I haven't run the 75-run live LLM token benchmark matrix yet (only the dry harness, `15` unit tests, and `10` routing evals), so I'm not claiming any verified token % reduction yet.

Repo (if you want to inspect `scripts/sync.py` or `.codex/agents/`): https://github.com/ElishPo3/agent-company

Would love feedback on the `.codex/agents/*.toml` tier mapping and the TTL file-claim structure.

---

## 2. OpenAI Developer Showcase Form Notes

- **Project Name:** Agent Company (`agent-company`)
- **Public GitHub URL:** https://github.com/ElishPo3/agent-company
- **Tech Stack:** Python 3.8+ (standard library only), PowerShell (`install.ps1`), Bash (`install.sh`), Git worktrees
- **OpenAI / Codex Features Used:** `AGENTS.md` open standard, `.codex/config.toml` (`multi_agent = true`), `.codex/agents/*.toml` (`model`, `model_reasoning_effort`, `developer_instructions`), `.agents/skills/*/SKILL.md`
- **Build Process Summary:** Built a zero-dependency compiler (`scripts/sync.py`) that compiles 17 role definitions and 10 workflow skills into native Codex TOML subagents and skills, paired with `company.py` for stack detection, 3-tier memory compaction, and worktree conflict prevention.

---

## 3. Claude Code (`r/ClaudeCode` / `r/ClaudeAI`) Technical Breakdown Draft

**Title:** `How I structured read-only tool allowlists, skill effort overrides, and git worktree claims in .claude/`

Sharing a technical setup I put together and open-sourced (MIT) after hitting two recurring issues in Claude Code: review agents accidentally editing files, and long sessions losing earlier architectural rationale during compaction.

**Three concrete patterns that worked well in `.claude/`:**
1. **Enforcing read-only reviewers via frontmatter `tools`:** In `.claude/agents/`, `security-auditor.md`, `code-reviewer.md`, `deep-researcher.md`, and `business-analyst.md` explicitly omit `Write` and `Bash` (`tools: ["Read", "Grep", "Glob"]`). We verify this in CI via unit tests so a refactor never accidentally grants write tools to an auditor.
2. **Scoping lightweight skills with `effort: low` + `allowed-tools`:** For `context-hygiene`, `company-dispatch`, and `early-drift-check`, `SKILL.md` sets `effort: low` and narrows `allowed-tools` while keeping `token-saver` / main session `model` untouched (`CLAUDE.md` stays <=100 lines and only *advises* `/model` or `/effort` manually—it never claims to auto-switch your active session model).
3. **3-tier memory before compaction (`company.py compact`) + `PreToolUse`/`PostToolUse` hooks:**
   - `hooks/safety_guard.py` intercepts destructive shell commands (`rm -rf /`, `git push --force main`, `cat .env`) with exit code `2`.
   - `hooks/telemetry_logger.py` logs sanitized events (redacting `sk-`, `gho_`, `AKIA`, `Bearer` tokens) to `.company/events.jsonl`.
   - `compact` preserves active decisions/pitfalls relevant to the current task in `.company/context/active-context.md` instead of letting compaction erase rationale.

Everything runs standalone for Claude Code (`./install.ps1 -Target claude` or `./install.sh --target claude`) with zero external Python dependencies (`15` unit tests passing, dry harness only so far—live LLM token benchmarks are still pending re-auth).

Repo: https://github.com/ElishPo3/agent-company

Curious how others here handle `.claude/agents/` tool restrictions vs hooks for multi-step refactors.

---

## 4. Antigravity Community (Google AI Developers Forum / Discord Showcase) Draft

**Title:** `Agent Company Plugin: 17 Roles, 10 SOP Skills, Safety & Telemetry Hooks for Antigravity`

Built an open-source (MIT) Antigravity plugin bundle (`agent-company`) that packages a structured engineering/product workflow (`plugin.json`, `rules/AGENTS.md`, `agents/*.md`, `skills/*/SKILL.md`, `hooks.json`, `assets/logo.svg`).

**What is included for Antigravity:**
- **Skills (`/company-dispatch`, `/early-drift-check`, `/context-hygiene`, `/using-git-worktrees`, etc.):** Standard `name`/`description` `SKILL.md` files (no unsupported frontmatter fields).
- **Hooks (`hooks.json`):**
  - `PreToolUse` (`run_command`): `hooks/safety_guard.py` asks/flags destructive deletes, force-pushes to `main`/`master`, destructive SQL, and direct `.env` reads.
  - `PostToolUse` (`run_command|write_to_file|edit_file`): `hooks/telemetry_logger.py` appends secret-redacted JSONL events to `.company/events.jsonl` (only when `.company/` is initialized in the workspace).
- **Honest model behavior:** `SKILL.md` and `rules/AGENTS.md` cannot auto-switch your active chat model; they advise the user on tier/effort, while `invoke_subagent` `Model` (`flash` / `pro` / `inherit`) handles delegated subagents.

**Install standalone in Antigravity:**
```powershell
.\install.ps1 -Target antigravity -Scope global -WithHooks
```
Repo: https://github.com/ElishPo3/agent-company
