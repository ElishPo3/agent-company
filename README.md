# Agent Company (`agent-company`)

A cross-platform **multi-agent software & product company** built from a single source of truth (`core/`) and compiled automatically into native configurations for:

- **Antigravity** (`plugin.json`, `rules/AGENTS.md`, `agents/*.md`, `skills/*/SKILL.md`)
- **Claude Code** (`CLAUDE.md`, `.claude/agents/*.md`, `.claude/skills/*/SKILL.md`, `.claude-plugin/plugin.json`)
- **OpenAI Codex CLI** (`AGENTS.md`, `.codex/config.toml`, `.codex/agents/*.toml`, `.agents/skills/*/SKILL.md`)

Whoever on your team uses Antigravity, Claude Code, or Codex CLI gets the **exact same 17 specialized company roles, 6 operating SOP skills, quality gates, and cross-AI handoff protocol**.

---

## Why This Exists

1. **Write Once, Compile to All 3:** Edit a role or workflow once under `core/`, run `python scripts/sync.py`, and all 3 AI platforms stay in sync.
2. **Token & Limit Optimization Built-In:** Every role specifies a `reasoning_tier` (`light`, `medium`, `high`) and `tools_profile` (`read_only`, `write`, `full`). Read-only reviewers and researchers use lighter/cheaper models and cannot mutate code.
3. **Cross-AI Continuity (`.company/`):** If one AI hits a rate/5-hour limit mid-task, `.company/board.md` and `.company/handoffs/latest.md` let you open another AI tool in the same repo and continue without losing context.

---

## Company Org Chart (17 Roles Across 5 Departments)

| Department | Roles |
| :--- | :--- |
| **Executive & Product** | `ceo-orchestrator`, `product-manager`, `business-analyst` |
| **Engineering** | `system-architect`, `backend-engineer`, `frontend-engineer`, `data-db-engineer`, `devops-sre` |
| **Quality & Optimization** | `qa-engineer`, `security-auditor`, `code-reviewer`, `performance-optimizer`, `refactoring-specialist` |
| **Research** | `deep-researcher` |
| **Design, Docs & Growth** | `ui-ux-designer`, `tech-writer`, `growth-seo-strategist` |

### Shared SOP Skills (`core/skills/`)
- `company-dispatch` — Task triage (Level 1 Fast-Track / Level 2 Feature / Level 3 Enterprise)
- `handoff-protocol` — Compact `<20`-line inter-agent & cross-AI handoff packets
- `spec-to-delivery` — End-to-end PRD -> Architecture -> Build -> QA -> Review pipeline
- `incident-debug` — Repro-first debugging + regression test SOP
- `security-gate` — Read-only pre-release OWASP/secrets/auth audit
- `context-hygiene` — Token-saving rules to protect Plus/Pro/API limits

---

## Quick Start

### 1. Clone and verify (optional if modifying `core/`)
```bash
git clone https://github.com/ElishPo3/agent-company.git
cd agent-company
python scripts/sync.py
python scripts/validate.py
```

### 2. Install into any project or globally

**Windows (PowerShell):**
```powershell
# Install all 3 platforms into a target project + initialize .company/ board
.\install.ps1 -Target all -Scope project -ProjectPath "C:\path\to\your-project" -InitWorkspace

# Or install globally for your user profile (Antigravity / Claude / Codex)
.\install.ps1 -Target all -Scope global
```

**macOS / Linux (Bash):**
```bash
chmod +x install.sh
./install.sh --target all --scope project --project /path/to/your-project --init-workspace
# Or global:
./install.sh --target all --scope global
```

You can also target a single platform with `antigravity`, `claude`, or `codex`.

---

## Editing or Adding New Agents

1. Add or edit markdown files under `core/agents/<department>/<role>.md` or skills under `core/skills/<skill>/SKILL.md`.
2. Recompile & validate (zero external dependencies, Python 3.8+):
   ```bash
   python scripts/sync.py
   python scripts/validate.py
   python -m unittest discover -s tests
   ```

---

## Repository Layout

```text
agent-company/
├── core/                  # Single source of truth (company.json, constitution.md, agents/, skills/)
├── adapters/              # Generated native bundles for antigravity/, claude/, and codex/
├── scripts/               # sync.py (compiler) and validate.py (schema & budget checker)
├── templates/             # .company/ workspace starter (board.md, handoffs/)
├── tests/                 # Unit tests for sync and validation
├── install.ps1            # Windows installer
└── install.sh             # macOS/Linux installer
```
