# Agent Company (`agent-company`)

A zero-dependency multi-agent engineering and product system compiled from a single `core/` source into standalone native bundles for **Codex CLI**, **Antigravity**, and **Claude Code** — each environment runs independently with no cross-tool connection required.

> **Verify before trusting:** `dispatch` returns a routing plan and model/effort recommendation; it does **not** execute agents on its own. Native subagent execution depends on each platform's runtime (`.codex/agents/*.toml`, Antigravity `invoke_subagent`, `.claude/agents/*.md`).

---

## Quick Start (Windows PowerShell)

Clone once, then install into **only the platform you use**:

```powershell
git clone https://github.com/ElishPo3/agent-company.git
cd agent-company

# 1. Codex CLI only
.\install.ps1 -Target codex -Scope project -ProjectPath "C:\path\to\your-project"

# 2. Antigravity only
.\install.ps1 -Target antigravity -Scope project -ProjectPath "C:\path\to\your-project"

# 3. Claude Code only
.\install.ps1 -Target claude -Scope project -ProjectPath "C:\path\to\your-project"
```

*(Use `-Scope global` to install into your user profile instead of a single project, or `./install.sh --platform ...` / `--target ...` on macOS/Linux. Optional flags: `-Profile full|startup|enterprise|rescue`, `-Packs ai-ml,mobile,3d-creative`, `-WithHooks`, `-InitWorkspace`, `-Mcp github,context7`.)*

### Where the Installer Writes Files

| Platform (`-Target`) | Project Scope (`-Scope project`) | Global Scope (`-Scope global`) |
| :--- | :--- | :--- |
| **`codex`** | `AGENTS.md` *(if absent)*, `.codex/config.toml` *(if absent)*, `.codex/agents/*.toml`, `.agents/skills/*` | `~/.codex/config.toml` *(if absent)*, `~/.codex/agents/*.toml`, `~/.agents/skills/*` |
| **`antigravity`** | `.agents/plugins/agent-company/` (`plugin.json`, `rules/AGENTS.md`, `agents/*.md`, `skills/*`, `assets/logo.svg`, optional `hooks.json`) | `~/.gemini/config/plugins/agent-company/` (same plugin bundle) |
| **`claude`** | `CLAUDE.md` *(if absent)*, `.claude-plugin/plugin.json`, `.claude/agents/*.md`, `.claude/skills/*` *(plus `.claude/hooks/` & `settings.json` if `-WithHooks` & absent)* | `~/.claude/agents/*.md`, `~/.claude/skills/*` |

*(Passing `-InitWorkspace` also creates `.company/` for local board, handoffs, memory, and stack profile; `-Mcp ...` in project scope creates `.mcp.json` if absent.)*

---

## First `dispatch` Example & Expected Output

Run the adaptive router on a task description:

```powershell
python scripts/company.py dispatch "Add priority filter to TaskStore in tasks.py with edge-case tests"
```

Observed output:

```text
Level:       Level 2 (Standard Feature) [Adaptive: 2]
Skill:       spec-to-delivery
ModelHint:   tier=balanced, effort=medium (subagents_only_advisory_main_session)
Parallel:    False
Agents:      product-manager -> backend-engineer -> qa-engineer
Reason:      Scoped feature (e.g., list filter): short plan, implementation, and edge-case tests.
```

---

## Run the Tests

Zero external dependencies (Python 3.8+ standard library; `git` required for `worktree` and benchmark baseline tests):

```powershell
python scripts/sync.py --check
python scripts/validate.py
python -m unittest discover -s tests -v
python evals/routing_evals.py
python benchmarks/sandbox_app/tests/test_app.py
```

---

## Implemented Features

| Feature | Implementation | Automatic vs. Advisory |
| :--- | :--- | :--- |
| **Single-Source Compiler** | `core/` (`17` core agents, `10` core skills) + `3` packs -> `scripts/sync.py` | **Code-enforced:** generates native bundles & verifies zero drift via `sync.py --check` and `validate.py`. |
| **Adaptive Triage (Levels 0–4)** | `scripts/company.py` (`dispatch_task`, `assess_drift`) | **Code-enforced in CLI** (`routing_evals.py` `10/10`); **advisory** inside agent markdown instructions. |
| **Model & Reasoning Routing** | `core/company.json`, `.codex/agents/*.toml`, `.claude/agents/*.md` | **Subagents/Skills:** `.codex/agents/*.toml` pins `model` & `model_reasoning_effort`; `.claude/agents/*.md` pins `model` and lightweight Claude skills set `effort: low`; Antigravity uses `invoke_subagent` `Model`. **Main chat:** advisory only on all 3 platforms. |
| **Read-Only Tool Isolation** | `core/company.json` (`tools_profile: read_only`), `scripts/security_utils.py` | **Code-enforced** in Claude `.claude/agents/*.md` (omits `Write`/`Bash`) and `worktree_mgr.py` claims; advisory in Codex/Antigravity prompt rules. |
| **Safety & Telemetry Hooks** | `hooks/safety_guard.py`, `hooks/telemetry_logger.py` | **Code-enforced** when `-WithHooks` is enabled (`PreToolUse` safety checks + redacted `.company/events.jsonl` logging). |
| **3-Tier Memory & `compact`** | `company.py compact`, `handoff`, `memory`, `security_utils.py` | **Code-enforced:** secret redaction, prompt-injection quarantine tags, `[STALE]` tracking, archive rotation, and `.company/resume-prompt.md`. |
| **Parallel `git worktree` Claims** | `scripts/worktree_mgr.py` (`create`, `list`, `recover`, `merge`) | **Code-enforced:** overlap rejection, TTL expiration recovery, conflict abort preserving both branches, post-merge test rollback. |
| **Stack Scanner & Dashboard** | `company.py init`, `company.py dashboard` | **Code-enforced:** detects Node/Python/Go/Rust/Flutter manifests and serves/exports local HTML Kanban + telemetry dashboard. |
| **Benchmark & Handoff Harness** | `benchmarks/run_benchmark.py`, `benchmarks/handoff_harness.py` | Dry structural harness + `context-cache` file-read probes verified locally; live LLM token benchmarks require user-authenticated `claude`/`codex` CLIs. |

See [docs/demo-30-45s.md](docs/demo-30-45s.md) for a 30–45 second walkthrough script across all 3 platforms.

---

## Architecture Overview

```mermaid
flowchart LR
    Core["core/ + packs/ (Single Source of Truth)"] --> Sync["scripts/sync.py"]
    Sync --> AG["adapters/antigravity/ (Plugin + Hooks)"]
    Sync --> CL["adapters/claude/ (CLAUDE.md + .claude/)"]
    Sync --> CX["adapters/codex/ (AGENTS.md + .codex/*.toml)"]

    AG -. "optional .company/ state" .- CL
    CL -. "optional .company/ state" .- CX
```

## Company Org Chart (17 Core Roles + 4 Pack Roles)

| Department | Core Roles | Optional Pack Roles |
| :--- | :--- | :--- |
| **Executive & Product** | `ceo-orchestrator`, `product-manager`, `business-analyst` | — |
| **Engineering** | `system-architect`, `backend-engineer`, `frontend-engineer`, `data-db-engineer`, `devops-sre` | `llm-engineer` (`ai-ml`), `mobile-engineer` (`mobile`), `3d-webgl-engineer` (`3d-creative`) |
| **Quality & Optimization** | `qa-engineer`, `security-auditor`, `code-reviewer`, `performance-optimizer`, `refactoring-specialist` | `eval-engineer` (`ai-ml`) |
| **Research** | `deep-researcher` | — |
| **Design, Docs & Growth** | `ui-ux-designer`, `tech-writer`, `growth-seo-strategist` | — |

---

## Company CLI (`scripts/company.py`) & Council (`scripts/council.py`)

```bash
# 1. Scan project stack & initialize .company/
python scripts/company.py init --project /path/to/your-project

# 2. Check which agents & pipeline a task should use
python scripts/company.py dispatch "Fix SQL injection risk in auth middleware"

# 3. Save a 300-500 token handoff packet
python scripts/company.py handoff --project . --from backend-engineer --to qa-engineer \
  --task "Implement OAuth callback" --files "src/auth.ts" --next "Add integration tests"

# 4. Record long-term project memory
python scripts/company.py memory --project . --type pitfall \
  --title "Redis TTL unit" --note "Session store expects seconds, not milliseconds."

# 5. Open live local Kanban, Event Timeline & Worktree dashboard
python scripts/company.py dashboard --project /path/to/your-project --port 8765

# 6. Scaffold a new custom role and recompile all 3 platforms
python scripts/company.py new-agent --name billing-specialist --department engineering \
  --description "Owns Stripe webhooks, idempotency, and invoicing."

# 7. Check early drift / scope creep / repeated failures
python scripts/company.py drift-check --planned-files "src/tasks.py" --actual-files "src/tasks.py,src/auth.py" --failed-attempts 2

# 8. Build 3-tier memory snapshot (Current State + Task Context + Indexed Archive) & resume prompt
python scripts/company.py compact --project . --query "auth"

# 9. Parallel git worktree isolation with file ownership claims, TTL recovery & safe merge
python scripts/company.py worktree create --project . --role backend-engineer --files "src/api.py"
python scripts/company.py worktree merge --project . --role backend-engineer --test-cmd "pytest"
python scripts/company.py worktree recover --project .

# 10. Optional second-opinion review on current git diff (requires installed CLIs)
python scripts/council.py detect
python scripts/council.py review --providers codex,claude --role security-auditor
```

---

## License

Licensed under the [MIT License](LICENSE).
