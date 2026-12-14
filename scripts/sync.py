#!/usr/bin/env python3
"""Compile Agent Company core definitions into native Antigravity, Claude Code, and Codex CLI adapters."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
CORE_DIR = ROOT / "core"
ADAPTERS_DIR = ROOT / "adapters"


def parse_frontmatter(text: str, source_name: str = "<string>") -> tuple[dict[str, Any], str]:
    """Parse simple YAML frontmatter (scalars and inline lists) without external dependencies."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError(f"{source_name}: missing opening YAML frontmatter '---'")

    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        raise ValueError(f"{source_name}: missing closing YAML frontmatter '---'")

    meta: dict[str, Any] = {}
    for raw_line in lines[1:end_idx]:
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise ValueError(f"{source_name}: invalid frontmatter line: {raw_line}")
        key, val = line.split(":", 1)
        key = key.strip()
        val = val.strip()
        if val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            meta[key] = [item.strip().strip("\"'") for item in inner.split(",") if item.strip()] if inner else []
        else:
            meta[key] = val.strip("\"'")

    body = "\n".join(lines[end_idx + 1 :]).lstrip("\n").rstrip() + "\n"
    return meta, body


def load_company_config() -> dict[str, Any]:
    """Load core/company.json."""
    return json.loads((CORE_DIR / "company.json").read_text(encoding="utf-8"))


def load_agents() -> list[dict[str, Any]]:
    """Load and sort all canonical agent definitions from core/agents/."""
    agents: list[dict[str, Any]] = []
    for path in sorted((CORE_DIR / "agents").rglob("*.md")):
        meta, body = parse_frontmatter(path.read_text(encoding="utf-8"), str(path))
        agents.append({"meta": meta, "body": body, "path": path})
    agents.sort(key=lambda a: (a["meta"].get("department", ""), a["meta"].get("name", "")))
    return agents


def load_skills() -> list[Path]:
    """Return sorted list of skill directories under core/skills/."""
    skills_dir = CORE_DIR / "skills"
    if not skills_dir.exists():
        return []
    return sorted(p for p in skills_dir.iterdir() if p.is_dir() and (p / "SKILL.md").exists())


def render_roster_table(agents: list[dict[str, Any]]) -> str:
    """Build a compact markdown routing table of all company roles."""
    rows = [
        "| Role | Department | Tier | Access | Purpose |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for agent in agents:
        m = agent["meta"]
        rows.append(
            f"| `{m['name']}` | {m['department']} | {m['reasoning_tier']} | {m['tools_profile']} | {m['description']} |"
        )
    return "\n".join(rows)


def copy_skills(skill_dirs: list[Path], dest_skills_dir: Path) -> None:
    """Copy canonical skill folders into a platform's skills directory."""
    dest_skills_dir.mkdir(parents=True, exist_ok=True)
    for skill_dir in skill_dirs:
        target = dest_skills_dir / skill_dir.name
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(skill_dir, target)


def toml_escape_multiline(text: str) -> str:
    """Safely format multiline string for TOML basic triple-quoted strings."""
    cleaned = text.replace("\\", "\\\\").replace('"""', '\\"\\"\\"')
    return f'"""\n{cleaned.rstrip()}\n"""'


def toml_escape_inline(text: str) -> str:
    """Safely format single-line TOML string."""
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def build_antigravity(config: dict[str, Any], constitution: str, agents: list[dict[str, Any]], skills: list[Path]) -> None:
    """Generate adapters/antigravity/ as an Antigravity plugin bundle."""
    out = ADAPTERS_DIR / "antigravity"
    if out.exists():
        shutil.rmtree(out)
    (out / "rules").mkdir(parents=True)
    (out / "agents").mkdir(parents=True)

    plugin_manifest = {
        "name": config["platforms"]["antigravity"]["plugin_name"],
        "displayName": config["displayName"],
        "version": config["version"],
        "description": config["description"],
        "author": config["author"],
        "repository": config["repository"],
        "suggestedPrompts": [
            "Act as ceo-orchestrator and deliver this feature using PM, Architect, Engineers, and QA",
            "Run code-reviewer and security-auditor on the current changes",
            "Diagnose this bug with incident-debug and verify with a regression test",
        ],
    }
    (out / "plugin.json").write_text(json.dumps(plugin_manifest, indent=2) + "\n", encoding="utf-8")

    roster = render_roster_table(agents)
    rules_content = (
        constitution.rstrip()
        + "\n\n## Role Routing Directory\n\n"
        + roster
        + "\n"
    )
    (out / "rules" / "AGENTS.md").write_text(rules_content, encoding="utf-8")

    for agent in agents:
        m = agent["meta"]
        md = (
            "---\n"
            f"name: {m['name']}\n"
            f"description: {json.dumps(m['description'])}\n"
            "---\n\n"
            + agent["body"]
        )
        (out / "agents" / f"{m['name']}.md").write_text(md, encoding="utf-8")

    copy_skills(skills, out / "skills")


def build_claude(config: dict[str, Any], agents: list[dict[str, Any]], skills: list[Path]) -> None:
    """Generate adapters/claude/ with CLAUDE.md, .claude/agents/, .claude/skills/, and .claude-plugin/."""
    out = ADAPTERS_DIR / "claude"
    if out.exists():
        shutil.rmtree(out)
    (out / ".claude" / "agents").mkdir(parents=True)
    (out / ".claude-plugin").mkdir(parents=True)

    plugin_manifest = {
        "name": config["name"],
        "version": config["version"],
        "description": config["description"],
        "author": {"name": config["author"]},
        "repository": config["repository"],
    }
    (out / ".claude-plugin" / "plugin.json").write_text(json.dumps(plugin_manifest, indent=2) + "\n", encoding="utf-8")

    claude_cfg = config["platforms"]["claude"]
    model_tiers = claude_cfg["model_tiers"]
    tools_profiles = claude_cfg["tools_profiles"]

    # Keep CLAUDE.md strictly under 100 lines for optimal context budget.
    roster_lines = [f"- `{a['meta']['name']}` ({a['meta']['department']}): {a['meta']['description']}" for a in agents]
    claude_md = "\n".join(
        [
            "# Agent Company (Claude Code)",
            "",
            "You lead **Agent Company**. Respond in the user's language; keep internal specs/handoffs in concise English.",
            "",
            "## Triage & Pipeline",
            "- **Level 1 (1–2 files):** Delegate to 1 specialist + `code-reviewer`.",
            "- **Level 2 (Feature):** `product-manager` -> `system-architect` -> parallel engineers -> `qa-engineer` -> `code-reviewer`.",
            "- **Level 3 (High-risk/System):** Add `deep-researcher` + `business-analyst` upfront; `security-auditor` + `devops-sre` + `tech-writer` before release.",
            "",
            "## Quality & Continuity Rules",
            "- Never report tests/builds passing without running them after final edits.",
            "- Track Level 2/3 state in `.company/board.md` and `.company/handoffs/latest.md` for cross-AI continuity.",
            "- Use skills in `.claude/skills/` (`company-dispatch`, `handoff-protocol`, `spec-to-delivery`, `incident-debug`, `security-gate`, `context-hygiene`).",
            "",
            "## Subagents (`.claude/agents/`)",
            *roster_lines,
            "",
        ]
    )
    (out / "CLAUDE.md").write_text(claude_md, encoding="utf-8")

    for agent in agents:
        m = agent["meta"]
        tools = json.dumps(tools_profiles[m["tools_profile"]])
        model = "inherit" if m["name"] == "ceo-orchestrator" else model_tiers[m["reasoning_tier"]]
        md = (
            "---\n"
            f"name: {m['name']}\n"
            f"description: {json.dumps(m['description'])}\n"
            f"tools: {tools}\n"
            f"model: {model}\n"
            "---\n\n"
            + agent["body"]
        )
        (out / ".claude" / "agents" / f"{m['name']}.md").write_text(md, encoding="utf-8")

    copy_skills(skills, out / ".claude" / "skills")


def build_codex(config: dict[str, Any], constitution: str, agents: list[dict[str, Any]], skills: list[Path]) -> None:
    """Generate adapters/codex/ with AGENTS.md, .codex/config.toml, .codex/agents/*.toml, and .agents/skills/."""
    out = ADAPTERS_DIR / "codex"
    if out.exists():
        shutil.rmtree(out)
    (out / ".codex" / "agents").mkdir(parents=True)

    codex_cfg = config["platforms"]["codex"]
    reasoning_tiers = codex_cfg["reasoning_tiers"]
    default_model = codex_cfg["default_model"]
    light_model = codex_cfg["light_model"]

    roster = render_roster_table(agents)
    agents_md = (
        constitution.rstrip()
        + "\n\n## Codex Subagents (`.codex/agents/*.toml`)\n\n"
        + roster
        + "\n"
    )
    (out / "AGENTS.md").write_text(agents_md, encoding="utf-8")

    config_toml = "\n".join(
        [
            "# Generated by Agent Company scripts/sync.py",
            "multi_agent = true",
            f"model = {toml_escape_inline(default_model)}",
            "",
        ]
    )
    (out / ".codex" / "config.toml").write_text(config_toml, encoding="utf-8")

    for agent in agents:
        m = agent["meta"]
        tier = m["reasoning_tier"]
        model = light_model if tier == "light" else default_model
        effort = reasoning_tiers[tier]
        toml_body = "\n".join(
            [
                "# Generated by Agent Company scripts/sync.py - do not edit directly",
                f"name = {toml_escape_inline(m['name'])}",
                f"description = {toml_escape_inline(m['description'])}",
                f"model = {toml_escape_inline(model)}",
                f"model_reasoning_effort = {toml_escape_inline(effort)}",
                f"developer_instructions = {toml_escape_multiline(agent['body'])}",
                "",
            ]
        )
        (out / ".codex" / "agents" / f"{m['name']}.toml").write_text(toml_body, encoding="utf-8")

    copy_skills(skills, out / ".agents" / "skills")


def sync_all() -> dict[str, int]:
    """Compile all 3 platform adapters from core/."""
    config = load_company_config()
    constitution = (CORE_DIR / "constitution.md").read_text(encoding="utf-8")
    agents = load_agents()
    skills = load_skills()

    build_antigravity(config, constitution, agents, skills)
    build_claude(config, agents, skills)
    build_codex(config, constitution, agents, skills)

    return {"agents": len(agents), "skills": len(skills)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile Agent Company core definitions into platform adapters.")
    parser.parse_args()
    counts = sync_all()
    print(f"Synced {counts['agents']} agents and {counts['skills']} skills across antigravity, claude, and codex.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
