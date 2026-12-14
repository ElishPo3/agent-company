---
name: company-dispatch
description: Use this skill when starting any user request to select Adaptive Level 0-4 from risk, dependencies, and change scope, handle dynamic escalation, and minimize coordination waste.
---

# Adaptive Company Dispatch SOP (Levels 0–4)

Classify every request by **risk, dependencies, and blast radius** (not raw line count):

| Level | When to Use | Agents & Execution |
| :--- | :--- | :--- |
| **0** | Answerable from existing context or single lookup | **0 subagents.** Answer directly; verify only missing facts. |
| **1** | Low-risk isolated tweak (e.g., button color, copy) | **1 specialist** (`frontend-engineer` or `backend-engineer`) + targeted check. |
| **2** | Standard scoped feature (e.g., add filter + edge cases) | Short plan -> 1 specialist -> `qa-engineer` / edge-case tests. |
| **3** | Independent UI + server changes | Split only when independent & authorized (`system-architect` contract -> parallel `backend-engineer` + `frontend-engineer` -> `qa-engineer` integration). |
| **4** | Permission rules, auth, payments, or data migrations | `system-architect` + owner + `security-auditor` + `qa-engineer` (risks, approvals, rollback plan, broad regression suite). |

## Dynamic Escalation & Guardrails
- Always record `initial_level` -> `final_level` and `escalation_reason` if mid-task discoveries reveal higher risk or tighter coupling.
- Never bypass safety checks or project tests at any level.
- Only run parallel agents when subtasks are genuinely independent and add coordination overhead to total budget awareness.
