#!/usr/bin/env python3
"""Routing evaluation suite verifying task triage and specialist assignment."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from company import dispatch_task

EVAL_CASES = [
    {
        "prompt": "Check if our login API has SQL injection or IDOR vulnerabilities",
        "must_include": ["security-auditor"],
        "expected_skill": "security-gate",
    },
    {
        "prompt": "The dashboard query is slow due to N+1 latency and large bundle size",
        "must_include": ["performance-optimizer"],
        "expected_skill": "context-hygiene",
    },
    {
        "prompt": "Fix a typo in the footer copyright label",
        "must_include": ["code-reviewer"],
        "max_agents": 3,
        "expected_skill": "company-dispatch",
    },
    {
        "prompt": "Investigate why checkout throws a 500 error crash on empty cart",
        "must_include": ["deep-researcher", "qa-engineer"],
        "expected_skill": "incident-debug",
    },
    {
        "prompt": "Build a multi-tenant SaaS billing and OAuth platform from scratch",
        "must_include": ["ceo-orchestrator", "system-architect", "security-auditor", "qa-engineer"],
        "expected_skill": "spec-to-delivery",
    },
    {
        "prompt": "Update README.md and API docs for the new webhook endpoint",
        "must_include": ["tech-writer"],
        "max_agents": 3,
        "expected_skill": "company-dispatch",
    },
    {
        "prompt": "Optimize technical SEO, sitemap, and Open Graph meta tags for landing page",
        "must_include": ["growth-seo-strategist", "frontend-engineer"],
        "expected_skill": "company-dispatch",
    },
]


def run_evals() -> tuple[int, int]:
    """Run all routing eval cases and return (passed, total)."""
    passed = 0
    for idx, case in enumerate(EVAL_CASES, start=1):
        res = dispatch_task(case["prompt"])
        ok = True
        for role in case["must_include"]:
            if role not in res["agents"]:
                print(f"[FAIL #{idx}] Missing '{role}' for prompt: {case['prompt']} -> {res['agents']}")
                ok = False
        if "max_agents" in case and len(res["agents"]) > case["max_agents"]:
            print(f"[FAIL #{idx}] Too many agents ({len(res['agents'])} > {case['max_agents']}): {res['agents']}")
            ok = False
        if res["primary_skill"] != case["expected_skill"]:
            print(f"[FAIL #{idx}] Expected skill '{case['expected_skill']}', got '{res['primary_skill']}'")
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
