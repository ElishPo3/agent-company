"""Comprehensive unit tests for Agent Company compiler, CLI, hooks, council, and evals."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "hooks"))
sys.path.insert(0, str(ROOT / "evals"))

import company
import council
import routing_evals
import safety_guard
import sync
import validate


class TestAgentCompany(unittest.TestCase):
    def test_sync_check_and_validate_succeed(self) -> None:
        counts, _ = sync.sync_all(check_only=False)
        self.assertEqual(counts["agents"], 17)
        self.assertEqual(counts["skills"], 10)
        self.assertEqual(counts["packs"], 3)

        _, diffs = sync.sync_all(check_only=True)
        self.assertEqual(diffs, [], f"Adapters out of sync: {diffs}")

        errors = validate.validate()
        self.assertEqual(errors, [], f"Unexpected validation errors: {errors}")

    def test_read_only_agents_exclude_write_tools_in_claude(self) -> None:
        for name in ("security-auditor", "code-reviewer", "deep-researcher", "business-analyst"):
            agent_file = sync.ADAPTERS_DIR / "claude" / ".claude" / "agents" / f"{name}.md"
            meta, _ = sync.parse_frontmatter(agent_file.read_text(encoding="utf-8"), str(agent_file))
            tools = meta["tools"]
            self.assertIsInstance(tools, list)
            self.assertNotIn("Write", tools, f"{name} should not have Write tool")
            self.assertNotIn("Bash", tools, f"{name} should not have Bash tool")

    def test_codex_reasoning_tiers_mapped(self) -> None:
        researcher_toml = (sync.ADAPTERS_DIR / "codex" / ".codex" / "agents" / "deep-researcher.toml").read_text(
            encoding="utf-8"
        )
        self.assertIn('model_reasoning_effort = "low"', researcher_toml)

        architect_toml = (sync.ADAPTERS_DIR / "codex" / ".codex" / "agents" / "system-architect.toml").read_text(
            encoding="utf-8"
        )
        self.assertIn('model_reasoning_effort = "high"', architect_toml)

    def test_company_init_handoff_memory_and_dashboard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            (proj / "package.json").write_text(
                json.dumps({"dependencies": {"next": "15.0.0"}, "scripts": {"test": "vitest", "build": "next build"}}),
                encoding="utf-8",
            )
            (proj / "pnpm-lock.yaml").write_text("", encoding="utf-8")

            info = company.detect_project_stack(proj)
            self.assertTrue(any("pnpm" in s and "next" in s for s in info["stack"]))
            self.assertEqual(info["commands"]["test"], "pnpm run test")

            company_dir = company.ensure_company_dir(proj)
            (company_dir / "project-profile.md").write_text(company.render_project_profile(proj, info), encoding="utf-8")

            ns_ho = company.build_parser().parse_args(
                [
                    "handoff",
                    "--project",
                    str(proj),
                    "--from",
                    "backend-engineer",
                    "--to",
                    "qa-engineer",
                    "--task",
                    "Implement /api/login",
                    "--next",
                    "Write auth integration tests",
                ]
            )
            self.assertEqual(ns_ho.func(ns_ho), 0)
            self.assertIn("backend-engineer -> qa-engineer", (company_dir / "handoffs" / "latest.md").read_text(encoding="utf-8"))

            ns_mem = company.build_parser().parse_args(
                [
                    "memory",
                    "--project",
                    str(proj),
                    "--type",
                    "pitfall",
                    "--title",
                    "Token expiry clock skew",
                    "--note",
                    "Allow 30s leeway in JWT verification.",
                ]
            )
            self.assertEqual(ns_mem.func(ns_mem), 0)
            self.assertIn("Token expiry clock skew", (company_dir / "memory" / "pitfalls.md").read_text(encoding="utf-8"))

            html_out = company.build_dashboard_html(proj)
            self.assertIn("Agent Company Dashboard", html_out)
            self.assertIn("Implement /api/login", html_out)

    def test_safety_guard_blocks_dangerous_and_allows_safe(self) -> None:
        self.assertIsNotNone(safety_guard.inspect_command("rm -rf /"))
        self.assertIsNotNone(safety_guard.inspect_command("git push --force origin main"))
        self.assertIsNotNone(safety_guard.inspect_command("cat .env"))
        self.assertIsNone(safety_guard.inspect_command("pytest -q"))
        self.assertIsNone(safety_guard.inspect_command("git status"))

    def test_council_dry_run(self) -> None:
        results = council.run_council_review(["codex", "claude"], "security-auditor", "diff --git a/app.py b/app.py", dry_run=True)
        self.assertEqual(len(results), 2)
        self.assertTrue(all(r["status"] == "dry-run" for r in results))

    def test_routing_evals_pass(self) -> None:
        passed, total = routing_evals.run_evals()
        self.assertEqual(passed, total)

    def test_adaptive_levels_and_escalation(self) -> None:
        l0 = company.dispatch_task("What does list_tasks return by default?")
        self.assertEqual(l0["final_level"], 0)
        self.assertEqual(l0["agents"], [])

        l4_one_liner = company.dispatch_task("One-line update to delete permission rule")
        self.assertEqual(l4_one_liner["final_level"], 4)
        self.assertIn("security-auditor", l4_one_liner["agents"])

        esc = company.dispatch_task("Fix label typo", risk_signal="Touches auth permission rule")
        self.assertTrue(esc["escalated"])
        self.assertEqual(esc["initial_level"], 1)
        self.assertEqual(esc["final_level"], 4)
        self.assertEqual(esc["recommended_tier"], "frontier")
        self.assertEqual(esc["recommended_effort"], "high")
        self.assertEqual(esc["auto_model_switching"], "subagents_only_advisory_main_session")

    def test_early_drift_detection(self) -> None:
        clean = company.assess_drift(["src/tasks.py"], ["src/tasks.py"], failed_attempts=1)
        self.assertFalse(clean["drift_detected"])

        retry_stop = company.assess_drift(["src/tasks.py"], ["src/tasks.py"], failed_attempts=2)
        self.assertTrue(retry_stop["drift_detected"])
        self.assertEqual(retry_stop["action"], "stop_and_realign")

        sens = company.assess_drift(["src/tasks.py"], ["src/tasks.py", "src/auth_permissions.py"], failed_attempts=0)
        self.assertTrue(sens["drift_detected"])
        self.assertEqual(sens["escalate_to_level"], 4)

    def test_standalone_single_platform_installs_are_isolated(self) -> None:
        import shutil
        import subprocess

        ps_exe = shutil.which("powershell") or shutil.which("pwsh")
        if not ps_exe:
            self.skipTest("PowerShell not available")

        for plat in ("codex", "antigravity", "claude"):
            with self.subTest(platform=plat):
                with tempfile.TemporaryDirectory() as tmp:
                    proj = Path(tmp)
                    subprocess.run(
                        [
                            ps_exe,
                            "-NoProfile",
                            "-ExecutionPolicy",
                            "Bypass",
                            "-File",
                            str(ROOT / "install.ps1"),
                            "-Target",
                            plat,
                            "-Scope",
                            "project",
                            "-ProjectPath",
                            str(proj),
                        ],
                        check=True,
                        capture_output=True,
                        text=True,
                    )
                    if plat == "codex":
                        self.assertTrue((proj / "AGENTS.md").exists())
                        self.assertTrue((proj / ".codex" / "config.toml").exists())
                        self.assertTrue((proj / ".agents" / "skills" / "early-drift-check" / "SKILL.md").exists())
                        self.assertFalse((proj / ".claude").exists())
                        self.assertFalse((proj / ".agents" / "plugins").exists())
                    elif plat == "antigravity":
                        ag_root = proj / ".agents" / "plugins" / "agent-company"
                        self.assertTrue((ag_root / "plugin.json").exists())
                        self.assertTrue((ag_root / "rules" / "AGENTS.md").exists())
                        self.assertTrue((ag_root / "skills" / "early-drift-check" / "SKILL.md").exists())
                        self.assertFalse((proj / ".claude").exists())
                        self.assertFalse((proj / ".codex").exists())
                    elif plat == "claude":
                        self.assertTrue((proj / "CLAUDE.md").exists())
                        self.assertTrue((proj / ".claude" / "agents" / "backend-engineer.md").exists())
                        self.assertTrue((proj / ".claude" / "skills" / "early-drift-check" / "SKILL.md").exists())
                        self.assertFalse((proj / ".codex").exists())
                        self.assertFalse((proj / ".agents").exists())


if __name__ == "__main__":
    unittest.main()
