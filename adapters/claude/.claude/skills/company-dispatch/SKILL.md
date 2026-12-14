---
name: company-dispatch
description: Use this skill when starting any user request to select Adaptive Level 0-4 from risk, dependencies, and change scope, cut unnecessary agents, and escalate early on drift.
effort: low
allowed-tools: Read, Grep, Glob
---

# Adaptive Company Dispatch SOP (Levels 0–4)

Classify every request by **risk, dependencies, and blast radius** (not raw line count):

| Level | When to Use | Agents & Execution | Recommended Tier / Effort |
| :--- | :--- | :--- | :--- |
| **0** | Answerable from existing context or single lookup | **0 subagents.** Answer directly; verify only missing facts. | Light / `low` (advisory) |
| **1** | Low-risk isolated tweak (e.g., button color, copy) | **1 specialist** implements, runs targeted check, and stops. | Light–Medium / `low` (advisory) |
| **2** | Standard scoped feature (e.g., add filter + edge cases) | Short plan -> 1 specialist -> `qa-engineer` / edge-case tests. | Balanced / `medium` |
| **3** | Independent UI + server changes | Split only when independent & authorized (`system-architect` -> parallel `backend-engineer` + `frontend-engineer` -> `qa-engineer`). | Balanced / `medium` |
| **4** | Permission rules, auth, payments, or data migrations | `system-architect` + owner + `security-auditor` + `qa-engineer` (risks, approvals, rollback plan, broad regression suite). | Frontier / `high` |

## Dynamic Escalation & Early Drift Stop
- Record `initial_level -> final_level` and `escalation_reason` if mid-task discoveries reveal higher risk or tighter coupling.
- Trigger `early-drift-check` immediately if 2 retries fail or edits touch unexpected sensitive files.
- Do not spin up extra reviewers or parallel agents when Level 0 or Level 1 suffices.
