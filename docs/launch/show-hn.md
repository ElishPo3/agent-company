# Hacker News `Show HN` Draft (Human-Posted — Review Only)

> **Compliance check (HN Show HN Guidelines):**
> - Prefix title with `Show HN:`
> - Link directly to the GitHub repository (`https://github.com/ElishPo3/agent-company`) with empty body text when submitting a URL, then post the author comment immediately below.
> - Builder tone: no superlatives ("best", "fastest", "first"), no unverified token-savings percentages, no vote solicitation.

---

## Title Options (Pick 1)
1. `Show HN: Agent Company – Compile 17 roles and 10 skills into Codex, Claude Code, and Antigravity`
2. `Show HN: Agent Company – Single-source subagents, worktree claims, and 3-tier memory for AI CLIs`

## Submission URL
`https://github.com/ElishPo3/agent-company`

---

## Top-Level Author Comment (Draft)

Hi HN,

I built `agent-company` because maintaining separate subagent prompts, `SKILL.md` workflows, and rules across Codex CLI, Claude Code, and Antigravity kept drifting out of sync—and default "always-max" agent workflows were burning usage limits on tiny edits.

How it works (zero third-party dependencies, Python 3.8+ standard library):

1. **Single source (`core/`) compiled to 3 standalone targets (`scripts/sync.py`):**
   - **Codex CLI:** `AGENTS.md`, `.codex/config.toml`, `.codex/agents/*.toml`, `.agents/skills/*/SKILL.md`
   - **Antigravity:** `plugin.json`, `rules/AGENTS.md`, `agents/*.md`, `skills/*/SKILL.md`, `hooks.json`
   - **Claude Code:** `CLAUDE.md` (<=100 lines), `.claude/agents/*.md` (tool allowlists restricting read-only roles), `.claude/skills/*/SKILL.md` (`effort: low` on lightweight skills), `.claude/settings.json`

   Each platform installs independently via `install.ps1` / `install.sh`—you do not need the other tools installed.

2. **Adaptive triage (`company.py dispatch`) & honest platform limits:**
   Instead of running a full multi-agent pipeline for a 1-line color tweak, `dispatch` classifies tasks into Levels 0–4 based on risk, dependencies, and blast radius (a 1-line permission or migration change still triggers Level 4). Note that `dispatch` is a deterministic planner/CLI helper—it prints a recommended pipeline and model/effort hint, and does not automatically execute agents or switch your active main-chat model (auto-pinning only applies to platform subagent configs or Claude skill `effort` frontmatter).

3. **Safety, memory compaction, and parallel worktrees:**
   - `hooks/safety_guard.py` & `hooks/telemetry_logger.py`: `PreToolUse` command checks and `PostToolUse` `.company/events.jsonl` logging with regex redaction for OpenAI/GitHub/AWS/Bearer tokens.
   - `company.py compact`: 3-tier continuity snapshot (current handoff, query-filtered non-stale decisions, and rotated archive).
   - `scripts/worktree_mgr.py`: `git worktree` isolation with file-ownership claims (`.company/claims.json` + TTL recovery), conflict abort that preserves both branches, and post-merge test rollback.

What is **not** done yet:
- I built an A/B/C benchmark harness (`benchmarks/run_benchmark.py`) and sandbox app, and ran structural/cache probes locally, but I have not yet run the full 75-run live LLM token/cost matrix because `codex` CLI is not on `PATH` and my `claude` CLI login expired. So I'm not claiming any measured LLM token-savings percentage yet.

Source, unit tests (`15` tests), and routing evals (`10` cases) are all MIT-licensed in the repo. Feedback on the worktree claim model or platform adapter schemas would be really helpful.
