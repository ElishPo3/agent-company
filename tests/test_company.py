"""Unit tests for Agent Company sync compiler and validator."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import sync
import validate


class TestAgentCompany(unittest.TestCase):
    def test_sync_and_validate_succeed(self) -> None:
        counts = sync.sync_all()
        self.assertEqual(counts["agents"], 17)
        self.assertEqual(counts["skills"], 6)
        errors = validate.validate()
        self.assertEqual(errors, [], f"Unexpected validation errors: {errors}")

    def test_read_only_agents_exclude_write_tools_in_claude(self) -> None:
        sync.sync_all()
        for name in ("security-auditor", "code-reviewer", "deep-researcher", "business-analyst"):
            agent_file = sync.ADAPTERS_DIR / "claude" / ".claude" / "agents" / f"{name}.md"
            meta, _ = sync.parse_frontmatter(agent_file.read_text(encoding="utf-8"), str(agent_file))
            tools = meta["tools"]
            self.assertIsInstance(tools, list)
            self.assertNotIn("Write", tools, f"{name} should not have Write tool")
            self.assertNotIn("Bash", tools, f"{name} should not have Bash tool")

    def test_codex_reasoning_tiers_mapped(self) -> None:
        sync.sync_all()
        researcher_toml = (sync.ADAPTERS_DIR / "codex" / ".codex" / "agents" / "deep-researcher.toml").read_text(
            encoding="utf-8"
        )
        self.assertIn('model_reasoning_effort = "low"', researcher_toml)

        architect_toml = (sync.ADAPTERS_DIR / "codex" / ".codex" / "agents" / "system-architect.toml").read_text(
            encoding="utf-8"
        )
        self.assertIn('model_reasoning_effort = "high"', architect_toml)

    def test_antigravity_plugin_manifest_valid(self) -> None:
        sync.sync_all()
        manifest = json.loads((sync.ADAPTERS_DIR / "antigravity" / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["name"], "agent-company")
        self.assertEqual(len(manifest["suggestedPrompts"]), 3)


if __name__ == "__main__":
    unittest.main()
