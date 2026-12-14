---
name: early-drift-check
description: Use this skill before big edits or whenever an agent enters wrong folders, repeats failures, or drifts in scope so you can steer or stop immediately.
effort: low
allowed-tools: Bash, Read, Grep, Glob
---

# Early Drift Detection & Mid-Flight Steer SOP

Catch wrong-direction work **before** burning tokens on wasted edits and test runs:

1. **Pre-Edit Alignment (Before Level 2–4 Edits):**
   - Restate the exact target file paths, non-goals, and verification command. Ask/clarify immediately if requirements conflict.
2. **Mid-Flight Steer (Never Wait for a Bad Run to Finish):**
   - If the agent enters the wrong directory or starts building an unrequested feature, **steer/interrupt immediately** instead of waiting for completion and re-running from scratch (in Codex CLI, set `follow-up behavior` to `steer` so new guidance redirects the active turn instead of queuing).
3. **2-Failure Circuit Breaker:**
   - If the same error or test fails **2 times** consecutively, **STOP editing**. Inspect the actual error output, trace root cause, or roll back the bad edit before retrying.
4. **Scope & Risk Escalation Trigger:**
   - If edits spill outside planned files or unexpectedly touch auth, permissions, secrets, or migrations, pause, escalate (`initial_level -> final_level`), and invoke `security-auditor` / `system-architect`.
5. **CLI Diagnostic Helper:**
   - `python scripts/company.py drift-check --planned-files "..." --actual-files "..." --failed-attempts 2`
