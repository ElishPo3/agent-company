# Agent Company (`agent-company`)

A cross-platform **multi-agent software & product company** built from a single source of truth (`core/` + `packs/`) and compiled automatically into native configurations for:

- **Antigravity** (`plugin.json`, `rules/AGENTS.md`, `agents/*.md`, `skills/*/SKILL.md`, `hooks.json`, `assets/logo.svg`)
- **Claude Code** (`CLAUDE.md`, `.claude/agents/*.md`, `.claude/skills/*/SKILL.md`, `.claude/settings.json`, `.claude-plugin/plugin.json`)
- **OpenAI Codex CLI** (`AGENTS.md`, `.codex/config.toml`, `.codex/agents/*.toml`, `.agents/skills/*/SKILL.md`)

Whoever on your team uses Antigravity, Claude Code, or Codex CLI gets the **exact same specialized company roles, operating SOP skills, quality gates, safety guards, and cross-AI continuity state**.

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
1. **Single Source of Truth (`core/`):** 17 specialized roles across 5 departments + 8 SOP skills compiled cleanly into all 3 platforms.
2. **Token & Limit Protection:** Tiered reasoning (`light`/`medium`/`high` mapped to `haiku`/`sonnet`/`opus` in Claude and `low`/`medium`/`high` in Codex) + read-only isolation for auditors/researchers.
3. **Cross-AI Continuity (`switch-ai` + `.company/`):** Hit a 5-hour or rate limit in Codex? Run `switch-ai` / `company.py handoff`, then open Claude Code or Antigravity in the same repo and continue right where you left off.
4. **Company Profiles (`-Profile`):** Choose `full` (17 roles), `startup` (6 fast MVP roles), `enterprise` (full governance), or `rescue` (6 legacy cleanup roles).
5. **Specialization Packs (`-Packs`):** Add optional domain squads: `ai-ml` (`llm-engineer`, `eval-engineer`, `rag-eval`), `mobile` (`mobile-engineer`), `3d-creative` (`3d-webgl-engineer`).
6. **Project Stack Scanner & Kanban Dashboard (`scripts/company.py`):** Auto-detects stack and test/build commands into `.company/project-profile.md`, logs architectural memory (`.company/memory/`), and serves a live local HTML Kanban dashboard.
7. **Cross-AI Council (`scripts/council.py`):** Request second-opinion reviews across installed AI CLIs (`codex`, `claude`, `gemini`).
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

# Full company + project stack scanner + AI-ML pack + safety hooks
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

# 7. Cross-AI second-opinion review on current git diff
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
