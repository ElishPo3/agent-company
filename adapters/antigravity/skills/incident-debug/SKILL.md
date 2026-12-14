---
name: incident-debug
description: Use this skill when diagnosing a bug, regression, failing test, or production incident across one or more files.
---

# Incident & Bug Triage SOP

1. **Locate & Reproduce (`deep-researcher` / `qa-engineer`):** Capture exact error message, stack trace, and minimal failing reproduction command before editing any code.
2. **Root-Cause Isolation:** Trace the failing input from entry point to failure point. Identify *why* it happens, not just where it crashes.
3. **Minimal Fix (Owner Specialist):** Apply the smallest clean fix at the root cause. Guard edge cases cleanly.
4. **Regression Guard (`qa-engineer`):** Add a regression test that fails without the fix and passes with it. Run the relevant suite and confirm zero regressions.
5. **Review (`code-reviewer`):** Verify no unintended side effects or swallowed errors were introduced.
