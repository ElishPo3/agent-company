#!/usr/bin/env python3
"""Validate canonical Agent Company definitions, packs, profiles, hooks, and generated adapters."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sync import ADAPTERS_DIR, CORE_DIR, load_agents, load_company_config, load_packs, load_skills, parse_frontmatter

REQUIRED_AGENT_FIELDS = {
    "name",
    "department",
    "description",
    "reasoning_tier",
    "tools_profile",
    "reports_to",
    "collaborates_with",
}


def validate() -> list[str]:
    """Return a list of validation errors (empty means valid)."""
    errors: list[str] = []
    config = load_company_config()
    agents = load_agents()
    skills = load_skills()
    packs = load_packs()

    if not agents:
        errors.append("No agents found under core/agents/")
        return errors

    valid_tiers = set(config["platforms"]["codex"]["reasoning_tiers"].keys())
    valid_profiles = set(config["platforms"]["claude"]["tools_profiles"].keys())
    seen_names: set[str] = set()

    # Include pack agent names in collaborator resolution scope after uniqueness check
    all_agents = list(agents)
    for pack in packs:
        all_agents.extend(pack["agents"])

    for agent in all_agents:
        m = agent["meta"]
        path = agent["path"]
        missing = REQUIRED_AGENT_FIELDS - set(m.keys())
        if missing:
            errors.append(f"{path}: missing required fields: {sorted(missing)}")
            continue
        name = m["name"]
        if name != path.stem:
            errors.append(f"{path}: frontmatter name '{name}' does not match filename '{path.stem}'")
        if name in seen_names:
            errors.append(f"{path}: duplicate agent name '{name}'")
        seen_names.add(name)
        if m["reasoning_tier"] not in valid_tiers:
            errors.append(f"{path}: invalid reasoning_tier '{m['reasoning_tier']}'")
        if m["tools_profile"] not in valid_profiles:
            errors.append(f"{path}: invalid tools_profile '{m['tools_profile']}'")
        if not agent["body"].strip():
            errors.append(f"{path}: empty system prompt body")

    for agent in all_agents:
        m = agent["meta"]
        for peer in m.get("collaborates_with", []):
            if peer not in seen_names:
                errors.append(f"{agent['path']}: unknown collaborator '{peer}'")
        reports_to = m.get("reports_to")
        if reports_to not in seen_names and reports_to != "user":
            errors.append(f"{agent['path']}: unknown reports_to '{reports_to}'")

    # Validate profiles.json
    profiles_file = CORE_DIR / "profiles.json"
    if not profiles_file.exists():
        errors.append("Missing core/profiles.json")
    else:
        profiles = json.loads(profiles_file.read_text(encoding="utf-8"))
        core_names = {a["meta"]["name"] for a in agents}
        for prof_name, prof_cfg in profiles.items():
            prof_agents = prof_cfg.get("agents")
            if isinstance(prof_agents, list):
                unknown = set(prof_agents) - core_names
                if unknown:
                    errors.append(f"profiles.json '{prof_name}' references unknown core agents: {sorted(unknown)}")

    all_skills = list(skills)
    for pack in packs:
        all_skills.extend(pack["skills"])

    for skill_dir in all_skills:
        skill_md = skill_dir / "SKILL.md"
        meta, body = parse_frontmatter(skill_md.read_text(encoding="utf-8"), str(skill_md))
        if meta.get("name") != skill_dir.name:
            errors.append(f"{skill_md}: frontmatter name '{meta.get('name')}' != directory '{skill_dir.name}'")
        if not meta.get("description"):
            errors.append(f"{skill_md}: missing description")
        if not body.strip():
            errors.append(f"{skill_md}: empty skill body")

    # Validate generated adapters
    ag_rules = ADAPTERS_DIR / "antigravity" / "rules" / "AGENTS.md"
    if not ag_rules.exists():
        errors.append("Missing adapters/antigravity/rules/AGENTS.md (run scripts/sync.py)")
    else:
        max_bytes = config["platforms"]["antigravity"]["rules_max_bytes"]
        size = len(ag_rules.read_bytes())
        if size > max_bytes:
            errors.append(f"Antigravity rules/AGENTS.md is {size} bytes (exceeds {max_bytes})")

    for json_file in (
        ADAPTERS_DIR / "antigravity" / "plugin.json",
        ADAPTERS_DIR / "antigravity" / "hooks.json",
        ADAPTERS_DIR / "claude" / ".claude" / "settings.json",
        ADAPTERS_DIR / "claude" / ".claude-plugin" / "plugin.json",
    ):
        if not json_file.exists():
            errors.append(f"Missing generated JSON file: {json_file}")
        else:
            json.loads(json_file.read_text(encoding="utf-8"))

    claude_md = ADAPTERS_DIR / "claude" / "CLAUDE.md"
    if not claude_md.exists():
        errors.append("Missing adapters/claude/CLAUDE.md")
    else:
        claude_text = claude_md.read_text(encoding="utf-8")
        line_count = len(claude_text.splitlines())
        if line_count > 100:
            errors.append(f"Claude CLAUDE.md has {line_count} lines (should stay <= 100)")
        if "Level 0" not in claude_text or "Level 4" not in claude_text or "early-drift-check" not in claude_text:
            errors.append("Claude CLAUDE.md missing Adaptive Levels 0-4 or early-drift-check rule")

    for skill_dir in skills:
        s = skill_dir.name
        ag_skill = ADAPTERS_DIR / "antigravity" / "skills" / s / "SKILL.md"
        cl_skill = ADAPTERS_DIR / "claude" / ".claude" / "skills" / s / "SKILL.md"
        cx_skill = ADAPTERS_DIR / "codex" / ".agents" / "skills" / s / "SKILL.md"
        for expected in (ag_skill, cl_skill, cx_skill):
            if not expected.exists():
                errors.append(f"Missing synced skill file: {expected}")
        if ag_skill.exists():
            ag_meta, _ = parse_frontmatter(ag_skill.read_text(encoding="utf-8"), str(ag_skill))
            if set(ag_meta.keys()) != {"name", "description"}:
                errors.append(f"Antigravity skill {s} has unsupported frontmatter keys: {set(ag_meta.keys())}")
        if cx_skill.exists():
            cx_meta, _ = parse_frontmatter(cx_skill.read_text(encoding="utf-8"), str(cx_skill))
            if set(cx_meta.keys()) != {"name", "description"}:
                errors.append(f"Codex skill {s} has unsupported frontmatter keys: {set(cx_meta.keys())}")
        if cl_skill.exists() and s in ("context-hygiene", "company-dispatch", "early-drift-check"):
            cl_meta, _ = parse_frontmatter(cl_skill.read_text(encoding="utf-8"), str(cl_skill))
            if cl_meta.get("effort") != "low" or "allowed-tools" not in cl_meta:
                errors.append(f"Claude skill {s} expected effort=low and allowed-tools")

    for agent in agents:
        name = agent["meta"]["name"]
        if not (ADAPTERS_DIR / "antigravity" / "agents" / f"{name}.md").exists():
            errors.append(f"Missing Antigravity agent: {name}.md")
        if not (ADAPTERS_DIR / "claude" / ".claude" / "agents" / f"{name}.md").exists():
            errors.append(f"Missing Claude agent: {name}.md")
        codex_toml = ADAPTERS_DIR / "codex" / ".codex" / "agents" / f"{name}.toml"
        if not codex_toml.exists():
            errors.append(f"Missing Codex agent: {name}.toml")
        else:
            toml_text = codex_toml.read_text(encoding="utf-8")
            if 'developer_instructions = """' not in toml_text or not toml_text.rstrip().endswith('"""'):
                errors.append(f"Malformed TOML multiline block in {codex_toml}")

    return errors


def main() -> int:
    errors = validate()
    if errors:
        print("Validation FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    agents = load_agents()
    skills = load_skills()
    packs = load_packs()
    print(f"Validation PASSED: {len(agents)} core agents, {len(skills)} core skills, {len(packs)} packs, all 3 adapters verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
