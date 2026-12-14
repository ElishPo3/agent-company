---
name: early-drift-check
description: Use this skill before big edits or whenever retries, scope creep, or unexpected files indicate a task may be heading in the wrong direction.
effort: low
allowed-tools: Bash, Read, Grep, Glob
---

# Early Drift Detection & Course-Correction SOP

Catch wrong-direction work **before** burning tokens on wasted edits:

1. **Pre-Edit Alignment (10 seconds before coding Level 2–4 work):**
   - State the target files, non-goals, and exact test command. If requirements conflict, ask or clarify before writing code.
2. **2-Failure Circuit Breaker:**
   - If the same error or test fails **2 times** in a row, **STOP editing**. Re-read the actual failure output, trace root cause, or roll back the bad edit before trying again.
3. **Scope & Risk Drift Trigger:**
   - If edits spill outside planned files or unexpectedly touch auth, permissions, secrets, or database migrations:
     - Pause immediately.
     - Escalate the task level (`initial_level -> final_level`) and invoke `security-auditor` / `system-architect` if Level 4.
4. **CLI Diagnostic Helper (optional):**
   - Run `python scripts/company.py drift-check --planned-files "..." --actual-files "..." --failed-attempts 2` to verify scope drift and risk triggers deterministically.
