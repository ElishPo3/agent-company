#!/usr/bin/env python3
"""Routing evaluation suite verifying Adaptive Levels 0-4, escalation, and specialist selection."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from company import dispatch_task

EVAL_CASES = [
    {
        "prompt": "What does filter_tasks return when status is empty?",
        "expected_level": 0,
        "must_include": [],
        "max_agents": 0,
        "expected_skill": "context-hygiene",
    },
    {
        "prompt": "Change the Save button color to teal in the task card",
        "expected_level": 1,
        "must_include": ["frontend-engineer"],
        "max_agents": 1,
        "expected_skill": "company-dispatch",
    },
    {
        "prompt": "Add a priority filter to the existing task list with edge-case tests",
        "expected_level": 2,
        "must_include": ["backend-engineer", "qa-engineer"],
        "max_agents": 4,
        "expected_skill": "spec-to-delivery",
    },
    {
        "prompt": "Build independent frontend UI and backend API changes for task archiving",
        "expected_level": 3,
        "must_include": ["system-architect", "backend-engineer", "frontend-engineer", "qa-engineer"],
        "expected_skill": "spec-to-delivery",
        "expect_parallel": True,
    },
    {
        "prompt": "One-line change to the admin permission rule for deleting tasks",
        "expected_level": 4,
        "must_include": ["security-auditor", "qa-engineer"],
        "expected_skill": "security-gate",
        "expect_parallel": False,
    },
    {
        "prompt": "Run a database schema migration to add user roles with rollback",
        "expected_level": 4,
        "must_include": ["data-db-engineer", "security-auditor", "qa-engineer"],
        "expected_skill": "security-gate",
    },
    {
        "prompt": "Investigate why checkout throws a 500 error crash on empty cart",
        "expected_level": 2,
        "must_include": ["deep-researcher", "qa-engineer"],
        "expected_skill": "incident-debug",
    },
    {
        "prompt": "The dashboard query is slow due to N+1 latency and large bundle size",
        "expected_level": 2,
        "must_include": ["performance-optimizer", "qa-engineer"],
        "expected_skill": "context-hygiene",
    },
    {
        "prompt": "Update README.md and API docs for the webhook endpoint",
        "expected_level": 1,
        "must_include": ["tech-writer"],
        "max_agents": 1,
        "expected_skill": "company-dispatch",
    },
    {
        "prompt": "Fix a typo in the footer copyright label",
        "expected_level": 1,
        "must_include": ["frontend-engineer"],
        "max_agents": 1,
        "expected_skill": "company-dispatch",
        "risk_signal": "Discovered it edits an auth permission check",
        "expected_escalated_level": 4,
    },
]


def run_evals() -> tuple[int, int]:
    """Run all routing and escalation eval cases and return (passed, total)."""
    passed = 0
    for idx, case in enumerate(EVAL_CASES, start=1):
        res = dispatch_task(case["prompt"], risk_signal=case.get("risk_signal", ""))
        ok = True
        expected_final = case.get("expected_escalated_level", case["expected_level"])

        if res["final_level"] != expected_final:
            print(f"[FAIL #{idx}] Expected level {expected_final}, got {res['final_level']}: {case['prompt']}")
            ok = False
        if "expected_escalated_level" in case:
            if not res["escalated"] or res["initial_level"] != case["expected_level"]:
                print(f"[FAIL #{idx}] Expected escalation {case['expected_level']} -> {expected_final}, got {res}")
                ok = False
        else:
            for role in case["must_include"]:
                if role not in res["agents"]:
                    print(f"[FAIL #{idx}] Missing '{role}' -> {res['agents']}")
                    ok = False
            if "max_agents" in case and len(res["agents"]) > case["max_agents"]:
                print(f"[FAIL #{idx}] Too many agents ({len(res['agents'])} > {case['max_agents']}): {res['agents']}")
                ok = False
            if res["primary_skill"] != case["expected_skill"]:
                print(f"[FAIL #{idx}] Expected skill '{case['expected_skill']}', got '{res['primary_skill']}'")
                ok = False
        if "expect_parallel" in case and res["parallel_allowed"] != case["expect_parallel"]:
            print(f"[FAIL #{idx}] Expected parallel={case['expect_parallel']}, got {res['parallel_allowed']}")
            ok = False
        if ok:
            passed += 1
    return passed, len(EVAL_CASES)


def main() -> int:
    passed, total = run_evals()
    print(f"Routing Evals: {passed}/{total} passed.")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
