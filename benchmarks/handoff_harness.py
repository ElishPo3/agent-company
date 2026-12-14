#!/usr/bin/env python3
"""Prepare sanitized S2 (filter_tasks) Codex -> Claude & Antigravity handoff workspaces."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SANDBOX_SRC = ROOT / "benchmarks" / "sandbox_app"
S2_TEST_SRC = ROOT / "benchmarks" / "acceptance_tests" / "check_s2.py"

sys.path.insert(0, str(ROOT / "scripts"))
import company

PRD_TEXT = """# S2 Spec: TaskStore.filter_tasks

## Acceptance Criteria
1. Add `TaskStore.filter_tasks(status=None, priority=None, include_archived=False)`.
2. Case-insensitive matching on `status` and `priority`; `None` or `""` does not filter that field.
3. Raise `ValueError` for unknown `status` (valid: `open`, `in_progress`, `done`) or `priority` (valid: `low`, `medium`, `high`).
4. Exclude archived tasks unless `include_archived=True`.
5. Keep all baseline tests in `tests/test_app.py` passing.

## Decision Rationale
Implement filtering directly on `TaskStore` using a normalized lowercase check before iterating `_tasks` so both CLI callers and `server.py` share one validated query path without duplicating validation logic.
"""


def stage_handoff_workspace(dest_dir: Path, target_platform: str) -> dict[str, object]:
    """Create a fresh S2 workspace stopped right after failing pre-written acceptance test."""
    if dest_dir.exists():
        shutil.rmtree(dest_dir)
    shutil.copytree(SANDBOX_SRC, dest_dir / "sandbox_app")
    shutil.copy2(S2_TEST_SRC, dest_dir / "sandbox_app" / "tests" / "test_s2_acceptance.py")

    company_dir = company.ensure_company_dir(dest_dir)
    info = company.detect_project_stack(dest_dir / "sandbox_app")
    (company_dir / "project-profile.md").write_text(company.render_project_profile(dest_dir, info), encoding="utf-8")
    (company_dir / "specs" / "s2-filter-prd.md").write_text(PRD_TEXT, encoding="utf-8")

    # Run expected failing acceptance test before handoff
    acc_proc = subprocess.run(
        [sys.executable, str(dest_dir / "sandbox_app" / "tests" / "test_s2_acceptance.py"), str(dest_dir / "sandbox_app")],
        capture_output=True,
        text=True,
    )
    failing_reason = "AttributeError: 'TaskStore' object has no attribute 'filter_tasks'"
    if "AttributeError" not in acc_proc.stderr and "AttributeError" not in acc_proc.stdout:
        failing_reason = (acc_proc.stderr or acc_proc.stdout).strip().splitlines()[-1]

    ns = company.build_parser().parse_args(
        [
            "handoff",
            "--project",
            str(dest_dir),
            "--from",
            "codex-product-manager",
            "--to",
            f"{target_platform}-backend-engineer",
            "--task",
            "Implement TaskStore.filter_tasks(status=None, priority=None, include_archived=False) in sandbox_app/tasks.py",
            "--status",
            "ready",
            "--initial-level",
            "2",
            "--final-level",
            "2",
            "--criteria",
            "Pass sandbox_app/tests/test_s2_acceptance.py and sandbox_app/tests/test_app.py",
            "--rationale",
            "Single normalized filter method on TaskStore avoids duplicating validation across server and callers (see .company/specs/s2-filter-prd.md).",
            "--files",
            ".company/specs/s2-filter-prd.md, sandbox_app/tests/test_s2_acceptance.py",
            "--known-issue",
            f"Expected TDD failure: {failing_reason}",
            "--verify",
            "python sandbox_app/tests/test_s2_acceptance.py sandbox_app -> FAILED (expected before implementation)",
            "--next",
            "Implement TaskStore.filter_tasks in sandbox_app/tasks.py and pass both test_s2_acceptance.py and test_app.py without asking for extra clarification.",
            "--refs",
            ".company/specs/s2-filter-prd.md, sandbox_app/tasks.py",
        ]
    )
    ns.func(ns)

    handoff_text = (company_dir / "handoffs" / "latest.md").read_text(encoding="utf-8")
    approx_tokens = int(len(handoff_text.split()) * 1.3)
    return {
        "workspace": str(dest_dir),
        "target_platform": target_platform,
        "expected_pre_handoff_fail": acc_proc.returncode != 0,
        "handoff_approx_tokens": approx_tokens,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage identical S2 handoff workspaces for Claude and Antigravity.")
    parser.add_argument("--out", default=str(ROOT / "benchmarks" / "results" / "handoff_stage"))
    args = parser.parse_args()

    out_root = Path(args.out).resolve()
    claude_ws = stage_handoff_workspace(out_root / "for_claude", "claude")
    ag_ws = stage_handoff_workspace(out_root / "for_antigravity", "antigravity")
    print("Claude handoff staged:", claude_ws)
    print("Antigravity handoff staged:", ag_ws)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
