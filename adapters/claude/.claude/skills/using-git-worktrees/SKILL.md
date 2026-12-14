---
name: using-git-worktrees
description: Use this skill for Level 3 parallel engineering work to isolate agent edits in separate git worktrees with explicit file ownership claims and safe merge verification.
---

# Parallel Git Worktree & File Ownership SOP

Use separate worktrees **only** for genuinely independent Level 3 subtasks (never for Level 0–2 single-specialist tasks):

1. **Claim Files Before Editing:**
   - Run `python scripts/company.py worktree create --role <role> --files "<path1>,<path2>" --ttl 1800`
   - Two active agents cannot claim overlapping files while a lock is valid.
2. **Work Inside Your Isolated Worktree:**
   - Edit only files within your claim and run targeted tests inside `.company/worktrees/<role>/`.
3. **Verify & Merge Deterministically:**
   - Run `python scripts/company.py worktree merge --role <role> --test-cmd "<test_cmd>"`
   - If a merge conflict is detected, the merge aborts cleanly preserving both branches so `ceo-orchestrator` / `code-reviewer` can resolve safely without losing work.
4. **Recover Stale Locks on Crashes:**
   - If an agent stops or times out, run `python scripts/company.py worktree recover` to release expired TTL claims while preserving the branch for inspection.
