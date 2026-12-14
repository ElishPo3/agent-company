---
name: company-dispatch
description: Use this skill when starting any non-trivial user request to classify task size (Level 1, 2, or 3), select the minimum effective agent roster, and coordinate parallel execution.
---

# Company Dispatch & Triage SOP

## Step 1: Classify Task Level
- **Level 1 (Fast-Track):** 1–2 files, clear fix or small change. Assign **1 specialist** (`backend-engineer`, `frontend-engineer`, etc.) + `code-reviewer`. Do not spin up PM or Architect.
- **Level 2 (Standard Feature):** Multi-file feature or API + UI change. Sequence:
  1. `product-manager` (brief acceptance criteria)
  2. `system-architect` (contracts & file plan)
  3. Parallel: `backend-engineer` + `frontend-engineer` (+ `data-db-engineer` if schema changes)
  4. `qa-engineer` (tests & execution)
  5. `code-reviewer` (final diff gate)
- **Level 3 (Enterprise / High-Risk):** Auth, payments, core architecture, or major greenfield system. Add `deep-researcher` + `business-analyst` upfront, `ui-ux-designer` before UI build, and `security-auditor` + `devops-sre` + `tech-writer` before release.

## Step 2: Parallelize Safe Work
Run independent read-only investigations (`deep-researcher`, `business-analyst`, `security-auditor`) or independent module builds (`backend-engineer` + `frontend-engineer` once contract is locked) concurrently.

## Step 3: Update Company Board
For Level 2/3 tasks, track status in `.company/board.md` so any AI platform (Antigravity, Claude Code, or Codex) can resume seamlessly.
