# 30–45 Second Demo Script (`agent-company`)

**Goal:** Show that one repository (`ElishPo3/agent-company`) installs cleanly and **independently** into **Codex CLI**, **Antigravity**, and **Claude Code** on Windows PowerShell, and demonstrate `company.py dispatch` with complete honesty about what is automatic vs. advisory.

---

## Setup Before Recording (10 seconds off-camera)

Create three empty demo directories in a scratch/temp folder so each platform is visibly isolated:

```powershell
$demo = Join-Path $env:TEMP "agent-company-demo"
Remove-Item -Recurse -Force $demo -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force "$demo\proj-codex", "$demo\proj-antigravity", "$demo\proj-claude" | Out-Null
```

---

## Shot-by-Shot Script (35–42 seconds total)

### 0:00–0:08 — Intro (Problem & Architecture)
* **Visual:** Terminal open inside `agent-company` repo root (`ls core/agents`, `ls adapters`).
* **Narration:** *"If you maintain prompts and subagents across Codex, Antigravity, and Claude Code, they drift fast. `agent-company` compiles 17 roles and 10 workflow skills from one `core/` folder into standalone bundles for each tool — no cross-tool connection needed."*

### 0:08–0:22 — Independent Installs for All 3 Platforms
* **Visual:** Run the 3 isolated project installs one after another and list each output folder:

```powershell
# 1. Codex only
.\install.ps1 -Target codex -Scope project -ProjectPath "$demo\proj-codex"
Get-ChildItem "$demo\proj-codex" -Force | Select-Object -ExpandProperty Name

# 2. Antigravity only
.\install.ps1 -Target antigravity -Scope project -ProjectPath "$demo\proj-antigravity"
Get-ChildItem "$demo\proj-antigravity\.agents\plugins\agent-company" | Select-Object -ExpandProperty Name

# 3. Claude Code only
.\install.ps1 -Target claude -Scope project -ProjectPath "$demo\proj-claude"
Get-ChildItem "$demo\proj-claude" -Force | Select-Object -ExpandProperty Name
```

* **Narration:** *"Each install creates only its own platform files: `AGENTS.md` and `.codex/agents/*.toml` for Codex, a native plugin bundle for Antigravity, and `CLAUDE.md` plus `.claude/agents/*.md` for Claude Code."*

### 0:22–0:35 — First `dispatch` & Honest Scope Clarification
* **Visual:** Run one `dispatch` command:

```powershell
python scripts/company.py dispatch "Add priority filter to TaskStore in tasks.py with edge-case tests"
```

* **Expected Output on Screen:**
```text
Level:       Level 2 (Standard Feature) [Adaptive: 2]
Skill:       spec-to-delivery
ModelHint:   tier=balanced, effort=medium (subagents_only_advisory_main_session)
Parallel:    False
Agents:      product-manager -> backend-engineer -> qa-engineer
Reason:      Scoped feature (e.g., list filter): short plan, implementation, and edge-case tests.
```

* **Narration (Crucial Honesty Line):** *"Notice what `dispatch` actually does: it classifies risk into Levels 0–4 and prints a recommended role pipeline and model/effort hint — it does **not** automatically spawn agents or switch your active chat model. Once inside your tool, Codex `.toml`, Antigravity `invoke_subagent`, or Claude `.claude/agents/*.md` handles delegation."*

### 0:35–0:42 — Closing Verification
* **Visual:** Quick test run:
```powershell
python scripts/sync.py --check
python -m unittest discover -s tests -q
```
* **Narration:** *"Zero external dependencies, verified by CI across Windows and Ubuntu. Clone `ElishPo3/agent-company` and install only the platform you use."*
