# Agent Company (`agent-company`)

A cross-platform **multi-agent software & product company** built from a single source of truth (`core/` + `packs/`) and compiled automatically into native configurations for:

- **Antigravity** (`plugin.json`, `rules/AGENTS.md`, `agents/*.md`, `skills/*/SKILL.md`, `hooks.json`, `assets/logo.svg`)
- **Claude Code** (`CLAUDE.md`, `.claude/agents/*.md`, `.claude/skills/*/SKILL.md`, `.claude/settings.json`, `.claude-plugin/plugin.json`)
- **OpenAI Codex CLI** (`AGENTS.md`, `.codex/config.toml`, `.codex/agents/*.toml`, `.agents/skills/*/SKILL.md`)

Whoever on your team uses **Antigravity alone**, **Claude Code alone**, or **Codex CLI alone** gets the **exact same specialized company roles, operating SOP skills, quality gates, safety guards, and early drift checks** — with zero cross-environment coupling required.

---

## Architecture Overview

```mermaid
flowchart LR
    Core["core/ + packs/ (Single Source of Truth)"] --> Sync["scripts/sync.py"]
    Sync --> AG["adapters/antigravity/ (Plugin + Hooks)"]
    Sync --> CL["adapters/claude/ (CLAUDE.md + .claude/)"]
    Sync --> CX["adapters/codex/ (AGENTS.md + .codex/*.toml)"]

    AG -. "shared .company/ state" .- CL
    CL -. "shared .company/ state" .- CX
```

### Key Features
1. **Single Source of Truth (`core/`):** 17 specialized roles across 5 departments + 9 SOP skills compiled cleanly into standalone bundles for all 3 platforms.
2. **Task-Matched Model & Reasoning Guidance (Automatic vs. Advisory):**
   - **Codex CLI:** `.codex/agents/*.toml` pins subagent `model` and `model_reasoning_effort` (`low`/`medium`/`high`); main-session `AGENTS.md`/`SKILL.md` **advises** the user (cannot auto-switch active session model).
   - **Antigravity:** Parent `invoke_subagent` selects `Model` (`flash`/`pro`/`inherit`); `SKILL.md`/`AGENTS.md` **advises** the user (cannot auto-switch active chat model).
   - **Claude Code:** `.claude/agents/*.md` pins subagent `model` (`haiku`/`sonnet`/`opus`), and lightweight skills (`context-hygiene`, `company-dispatch`, `early-drift-check`) use Claude-native `effort: low` + `allowed-tools`; `CLAUDE.md` **advises** `/model` or `/effort` for the main session.
3. **Lean Work & Early Drift Detection (`early-drift-check` + `company.py drift-check`):** Adaptive Levels 0–4 prevent over-engineering trivial work, while a 2-failure circuit breaker and scope-drift checker catch wrong-direction edits early.
4. **Optional Continuity (`switch-ai` + `.company/`):** Works standalone across fresh sessions inside one environment (and remains portable if you ever switch tools).
5. **Company Profiles (`-Profile`):** Choose `full` (17 roles), `startup` (6 fast MVP roles), `enterprise` (full governance), or `rescue` (6 legacy cleanup roles).
6. **Specialization Packs (`-Packs`):** Add optional domain squads: `ai-ml` (`llm-engineer`, `eval-engineer`, `rag-eval`), `mobile` (`mobile-engineer`), `3d-creative` (`3d-webgl-engineer`).
7. **Project Stack Scanner & Kanban Dashboard (`scripts/company.py`):** Auto-detects stack and test/build commands into `.company/project-profile.md`, logs architectural memory (`.company/memory/`), and serves a live local HTML Kanban dashboard.
8. **Safety Hooks & MCP Presets:** Optional `PreToolUse` safety guard (`hooks/safety_guard.py`) and ready-to-use MCP templates (`github`, `postgres`, `playwright`, `context7`).

---

## Company Org Chart (17 Core Roles + 4 Pack Roles)

| Department | Core Roles | Optional Pack Roles |
| :--- | :--- | :--- |
| **Executive & Product** | `ceo-orchestrator`, `product-manager`, `business-analyst` | — |
| **Engineering** | `system-architect`, `backend-engineer`, `frontend-engineer`, `data-db-engineer`, `devops-sre` | `llm-engineer` (`ai-ml`), `mobile-engineer` (`mobile`), `3d-webgl-engineer` (`3d-creative`) |
| **Quality & Optimization** | `qa-engineer`, `security-auditor`, `code-reviewer`, `performance-optimizer`, `refactoring-specialist` | `eval-engineer` (`ai-ml`) |
| **Research** | `deep-researcher` | — |
| **Design, Docs & Growth** | `ui-ux-designer`, `tech-writer`, `growth-seo-strategist` | — |

---

## Quick Start

### 1. Install into a Project or Globally

**Windows (PowerShell):**
```powershell
git clone https://github.com/ElishPo3/agent-company.git
cd agent-company

# Install for a single environment only (no cross-tool dependency):
.\install.ps1 -Target codex -Scope project -ProjectPath "C:\path\to\your-project"
.\install.ps1 -Target antigravity -Scope project -ProjectPath "C:\path\to\your-project"
.\install.ps1 -Target claude -Scope project -ProjectPath "C:\path\to\your-project"

# Or install all 3 + project stack scanner + AI-ML pack + safety hooks
.\install.ps1 -Target all -Scope project -ProjectPath "C:\path\to\your-project" -Profile full -Packs ai-ml -WithHooks -InitWorkspace

# Lean 6-role startup profile globally across all 3 platforms
.\install.ps1 -Target all -Scope global -Profile startup

# Include optional MCP presets (.mcp.json)
.\install.ps1 -Target all -Scope project -ProjectPath "C:\path\to\your-project" -Mcp github,context7 -InitWorkspace
```

**macOS / Linux (Bash):**
```bash
chmod +x install.sh
./install.sh --target all --scope project --project /path/to/your-project --profile full --packs ai-ml --with-hooks --init-workspace
```

---

## Company CLI (`scripts/company.py`) & Council (`scripts/council.py`)

```bash
# 1. Scan project stack & initialize .company/
python scripts/company.py init --project /path/to/your-project

# 2. Check which agents & pipeline a task should use
python scripts/company.py dispatch "Fix SQL injection risk in auth middleware"

# 3. Save a cross-AI handoff before switching tools (e.g., Codex -> Claude/Antigravity)
python scripts/company.py handoff --project . --from backend-engineer --to qa-engineer \
  --task "Implement OAuth callback" --files "src/auth.ts" --next "Add integration tests"

# 4. Record long-term project memory
python scripts/company.py memory --project . --type pitfall \
  --title "Redis TTL unit" --note "Session store expects seconds, not milliseconds."

# 5. Open live local Kanban & Handoff dashboard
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

# 10. Cross-AI second-opinion review on current git diff
python scripts/council.py detect
python scripts/council.py review --providers codex,claude --role security-auditor
```

---

## Cross-AI Handoff Example (Never Lose Progress on Rate Limits)

1. In **Codex CLI**, when approaching your 5-hour/weekly cap, ask Codex to run the **`switch-ai`** skill (or run `company.py handoff`).
2. Codex updates `.company/board.md` and `.company/handoffs/latest.md`.
3. Open **Claude Code** or **Antigravity** in the same repository and say:
   > *"Read `.company/project-profile.md`, `.company/board.md`, and `.company/handoffs/latest.md`, then continue from Next Action."*

---

## Verification & CI

Zero external dependencies (Python 3.8+ standard library only):

```bash
python scripts/sync.py
python scripts/sync.py --check
python scripts/validate.py
python -m unittest discover -s tests -v
python evals/routing_evals.py
```

Licensed under the [MIT License](LICENSE).
