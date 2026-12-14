#!/usr/bin/env python3
"""Compile Agent Company core definitions and packs into native Antigravity, Claude Code, and Codex CLI adapters."""

from __future__ import annotations

import argparse
import filecmp
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
CORE_DIR = ROOT / "core"
PACKS_DIR = ROOT / "packs"
HOOKS_DIR = ROOT / "hooks"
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


def load_agents_from(agents_root: Path) -> list[dict[str, Any]]:
    """Load and sort canonical agent definitions from a directory tree."""
    if not agents_root.exists():
        return []
    agents: list[dict[str, Any]] = []
    for path in sorted(agents_root.rglob("*.md")):
        meta, body = parse_frontmatter(path.read_text(encoding="utf-8"), str(path))
        agents.append({"meta": meta, "body": body, "path": path})
    agents.sort(key=lambda a: (a["meta"].get("department", ""), a["meta"].get("name", "")))
    return agents


def load_agents() -> list[dict[str, Any]]:
    """Load core agents."""
    return load_agents_from(CORE_DIR / "agents")


def load_skills_from(skills_root: Path) -> list[Path]:
    """Return sorted list of skill directories under a skills root."""
    if not skills_root.exists():
        return []
    return sorted(p for p in skills_root.iterdir() if p.is_dir() and (p / "SKILL.md").exists())


def load_skills() -> list[Path]:
    """Load core skills."""
    return load_skills_from(CORE_DIR / "skills")


def load_packs() -> list[dict[str, Any]]:
    """Load optional specialization packs from packs/."""
    if not PACKS_DIR.exists():
        return []
    packs: list[dict[str, Any]] = []
    for pack_dir in sorted(p for p in PACKS_DIR.iterdir() if p.is_dir() and (p / "pack.json").exists()):
        manifest = json.loads((pack_dir / "pack.json").read_text(encoding="utf-8"))
        packs.append(
            {
                "name": manifest["name"],
                "manifest": manifest,
                "dir": pack_dir,
                "agents": load_agents_from(pack_dir / "agents"),
                "skills": load_skills_from(pack_dir / "skills"),
            }
        )
    return packs


def render_roster_table(agents: list[dict[str, Any]]) -> str:
    """Build a compact markdown routing table of company roles."""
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


def write_agent_files_for_platforms(
    config: dict[str, Any],
    agents: list[dict[str, Any]],
    ag_agents_dir: Path,
    claude_agents_dir: Path,
    codex_agents_dir: Path,
) -> None:
    """Emit native agent files for all 3 platforms into the given target folders."""
    ag_agents_dir.mkdir(parents=True, exist_ok=True)
    claude_agents_dir.mkdir(parents=True, exist_ok=True)
    codex_agents_dir.mkdir(parents=True, exist_ok=True)

    claude_cfg = config["platforms"]["claude"]
    model_tiers = claude_cfg["model_tiers"]
    tools_profiles = claude_cfg["tools_profiles"]
    codex_cfg = config["platforms"]["codex"]
    reasoning_tiers = codex_cfg["reasoning_tiers"]
    default_model = codex_cfg["default_model"]
    light_model = codex_cfg["light_model"]

    for agent in agents:
        m = agent["meta"]
        name = m["name"]

        # Antigravity
        ag_md = (
            "---\n"
            f"name: {name}\n"
            f"description: {json.dumps(m['description'])}\n"
            "---\n\n"
            + agent["body"]
        )
        (ag_agents_dir / f"{name}.md").write_text(ag_md, encoding="utf-8")

        # Claude Code
        tools = json.dumps(tools_profiles[m["tools_profile"]])
        model = "inherit" if name == "ceo-orchestrator" else model_tiers[m["reasoning_tier"]]
        cl_md = (
            "---\n"
            f"name: {name}\n"
            f"description: {json.dumps(m['description'])}\n"
            f"tools: {tools}\n"
            f"model: {model}\n"
            "---\n\n"
            + agent["body"]
        )
        (claude_agents_dir / f"{name}.md").write_text(cl_md, encoding="utf-8")

        # Codex CLI
        tier = m["reasoning_tier"]
        cx_model = light_model if tier == "light" else default_model
        effort = reasoning_tiers[tier]
        toml_body = "\n".join(
            [
                "# Generated by Agent Company scripts/sync.py - do not edit directly",
                f"name = {toml_escape_inline(name)}",
                f"description = {toml_escape_inline(m['description'])}",
                f"model = {toml_escape_inline(cx_model)}",
                f"model_reasoning_effort = {toml_escape_inline(effort)}",
                f"developer_instructions = {toml_escape_multiline(agent['body'])}",
                "",
            ]
        )
        (codex_agents_dir / f"{name}.toml").write_text(toml_body, encoding="utf-8")


def build_antigravity(
    out: Path,
    config: dict[str, Any],
    constitution: str,
    agents: list[dict[str, Any]],
    skills: list[Path],
) -> None:
    """Generate Antigravity plugin bundle including hooks and SVG logo."""
    (out / "rules").mkdir(parents=True, exist_ok=True)
    (out / "agents").mkdir(parents=True, exist_ok=True)
    (out / "hooks").mkdir(parents=True, exist_ok=True)
    (out / "assets").mkdir(parents=True, exist_ok=True)

    logo_src = CORE_DIR / "assets" / "logo.svg"
    if logo_src.exists():
        shutil.copy2(logo_src, out / "assets" / "logo.svg")

    guard_src = HOOKS_DIR / "safety_guard.py"
    telem_src = HOOKS_DIR / "telemetry_logger.py"
    hooks_json: dict[str, Any] = {}
    if guard_src.exists():
        shutil.copy2(guard_src, out / "hooks" / "safety_guard.py")
        hooks_json["agent-company-safety-guard"] = {
            "PreToolUse": [
                {
                    "matcher": "run_command",
                    "hooks": [{"type": "command", "command": "python hooks/safety_guard.py", "timeout": 10}],
                }
            ]
        }
    if telem_src.exists():
        shutil.copy2(telem_src, out / "hooks" / "telemetry_logger.py")
        hooks_json["agent-company-telemetry"] = {
            "PostToolUse": [
                {
                    "matcher": "run_command|write_to_file|edit_file",
                    "hooks": [{"type": "command", "command": "python hooks/telemetry_logger.py", "timeout": 5}],
                }
            ]
        }
    if hooks_json:
        (out / "hooks.json").write_text(json.dumps(hooks_json, indent=2) + "\n", encoding="utf-8")

    plugin_manifest = {
        "name": config["platforms"]["antigravity"]["plugin_name"],
        "displayName": config["displayName"],
        "version": config["version"],
        "description": config["description"],
        "logo": "assets/logo.svg",
        "author": config["author"],
        "repository": config["repository"],
        "suggestedPrompts": [
            "Act as ceo-orchestrator and deliver this feature using adaptive Levels 0-4",
            "Run code-reviewer and security-auditor on the current changes",
            "Use early-drift-check to review scope creep or repeated test failures",
        ],
    }
    (out / "plugin.json").write_text(json.dumps(plugin_manifest, indent=2) + "\n", encoding="utf-8")

    rules_content = (
        constitution.rstrip()
        + "\n\n## Role Routing Directory\n\n"
        + render_roster_table(agents)
        + "\n"
    )
    (out / "rules" / "AGENTS.md").write_text(rules_content, encoding="utf-8")
    copy_skills(skills, out / "skills")


def build_claude(out: Path, config: dict[str, Any], agents: list[dict[str, Any]], skills: list[Path]) -> None:
    """Generate Claude Code adapter bundle."""
    (out / ".claude" / "agents").mkdir(parents=True, exist_ok=True)
    (out / ".claude" / "hooks").mkdir(parents=True, exist_ok=True)
    (out / ".claude-plugin").mkdir(parents=True, exist_ok=True)

    plugin_manifest = {
        "name": config["name"],
        "version": config["version"],
        "description": config["description"],
        "author": {"name": config["author"]},
        "repository": config["repository"],
    }
    (out / ".claude-plugin" / "plugin.json").write_text(json.dumps(plugin_manifest, indent=2) + "\n", encoding="utf-8")

    guard_src = HOOKS_DIR / "safety_guard.py"
    telem_src = HOOKS_DIR / "telemetry_logger.py"
    claude_hooks: dict[str, Any] = {}
    if guard_src.exists():
        shutil.copy2(guard_src, out / ".claude" / "hooks" / "safety_guard.py")
        claude_hooks["PreToolUse"] = [
            {
                "matcher": "Bash",
                "hooks": [{"type": "command", "command": "python .claude/hooks/safety_guard.py"}],
            }
        ]
    if telem_src.exists():
        shutil.copy2(telem_src, out / ".claude" / "hooks" / "telemetry_logger.py")
        claude_hooks["PostToolUse"] = [
            {
                "matcher": "Bash|Write|Edit",
                "hooks": [{"type": "command", "command": "python .claude/hooks/telemetry_logger.py"}],
            }
        ]
    if claude_hooks:
        (out / ".claude" / "settings.json").write_text(json.dumps({"hooks": claude_hooks}, indent=2) + "\n", encoding="utf-8")

    roster_lines = [f"- `{a['meta']['name']}` ({a['meta']['department']}): {a['meta']['description']}" for a in agents]
    claude_md = "\n".join(
        [
            "# Agent Company (Claude Code)",
            "",
            "You lead **Agent Company** standalone inside Claude Code (treat this file as a **compact router**). Reply in the user's language; keep internal specs concise.",
            "",
            "## Adaptive Mode (Levels 0–4) & Early Drift Stop",
            "- **Level 0 (Question):** Direct answer from context or 1 lookup. Zero subagents.",
            "- **Level 1 (Isolated tweak):** 1 specialist + targeted check; stop once verified.",
            "- **Level 2 (Scoped feature):** Short plan -> 1 specialist -> edge-case tests (`qa-engineer`).",
            "- **Level 3 (Parallel UI/API or batch):** `Brain & Hands` — high-tier plans & verifies, economical subagents run bounded slices. Never spawn teams for 5-min tasks.",
            "- **Level 4 (Auth/Permissions/Migrations):** Risk + approvals + rollback + `security-auditor` + broad tests.",
            "- **Early Drift / Steer:** Interrupt/realign immediately on wrong paths or 2 repeated failures; pass exact file paths (`@file`) instead of blind repo searches.",
            "",
            "## Model, Effort & Continuity Rules",
            "- Start at the lowest sufficient model/effort (`low`/`medium`); escalate only if needed. `CLAUDE.md` cannot switch the active session model automatically — advise `/model` or `/effort`. `.claude/agents/*.md` sets subagent `model`, and lightweight skills set `effort: low`.",
            "- Never report tests/builds passing without running them after final edits.",
            "- Externalize decisions, rejected options, and file paths to `.company/memory/decisions.md` and `.company/handoffs/latest.md` before chat compaction drops context.",
            "- Keep unused MCPs off; load skills in `.claude/skills/` only as needed (`company-dispatch`, `early-drift-check`, `context-hygiene`).",
            "",
            "## Subagents (`.claude/agents/`)",
            *roster_lines,
            "",
        ]
    )
    (out / "CLAUDE.md").write_text(claude_md, encoding="utf-8")
    copy_skills(skills, out / ".claude" / "skills")
    claude_skill_overrides = {
        "context-hygiene": ("low", "Read, Grep, Glob"),
        "company-dispatch": ("low", "Read, Grep, Glob"),
        "early-drift-check": ("low", "Bash, Read, Grep, Glob"),
    }
    for skill_name, (effort, tools) in claude_skill_overrides.items():
        skill_file = out / ".claude" / "skills" / skill_name / "SKILL.md"
        if skill_file.exists():
            meta, body = parse_frontmatter(skill_file.read_text(encoding="utf-8"), str(skill_file))
            updated = (
                "---\n"
                f"name: {meta['name']}\n"
                f"description: {meta['description']}\n"
                f"effort: {effort}\n"
                f"allowed-tools: {tools}\n"
                "---\n\n"
                + body
            )
            skill_file.write_text(updated, encoding="utf-8")


def build_codex(out: Path, config: dict[str, Any], constitution: str, agents: list[dict[str, Any]], skills: list[Path]) -> None:
    """Generate Codex CLI adapter bundle."""
    (out / ".codex" / "agents").mkdir(parents=True, exist_ok=True)
    default_model = config["platforms"]["codex"]["default_model"]

    agents_md = (
        constitution.rstrip()
        + "\n\n## Codex Subagents (`.codex/agents/*.toml`)\n\n"
        + render_roster_table(agents)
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
    copy_skills(skills, out / ".agents" / "skills")


def build_into(target_root: Path) -> dict[str, int]:
    """Build all adapters and optional packs into target_root."""
    config = load_company_config()
    constitution = (CORE_DIR / "constitution.md").read_text(encoding="utf-8")
    agents = load_agents()
    skills = load_skills()
    packs = load_packs()

    ag_out = target_root / "antigravity"
    cl_out = target_root / "claude"
    cx_out = target_root / "codex"

    build_antigravity(ag_out, config, constitution, agents, skills)
    build_claude(cl_out, config, agents, skills)
    build_codex(cx_out, config, constitution, agents, skills)
    write_agent_files_for_platforms(
        config,
        agents,
        ag_out / "agents",
        cl_out / ".claude" / "agents",
        cx_out / ".codex" / "agents",
    )

    for pack in packs:
        pack_out = target_root / "packs" / pack["name"]
        write_agent_files_for_platforms(
            config,
            pack["agents"],
            pack_out / "antigravity" / "agents",
            pack_out / "claude" / ".claude" / "agents",
            pack_out / "codex" / ".codex" / "agents",
        )
        if pack["skills"]:
            copy_skills(pack["skills"], pack_out / "antigravity" / "skills")
            copy_skills(pack["skills"], pack_out / "claude" / ".claude" / "skills")
            copy_skills(pack["skills"], pack_out / "codex" / ".agents" / "skills")

    return {"agents": len(agents), "skills": len(skills), "packs": len(packs)}


def trees_match(dir_a: Path, dir_b: Path) -> list[str]:
    """Compare two directory trees cleanly and return mismatch descriptions."""
    diffs: list[str] = []
    if not dir_a.exists() or not dir_b.exists():
        return [f"Missing directory: {dir_a if not dir_a.exists() else dir_b}"]

    files_a = {p.relative_to(dir_a).as_posix(): p for p in sorted(dir_a.rglob("*")) if p.is_file()}
    files_b = {p.relative_to(dir_b).as_posix(): p for p in sorted(dir_b.rglob("*")) if p.is_file()}

    for rel in sorted(set(files_a.keys()) - set(files_b.keys())):
        diffs.append(f"Extra file in adapters/: {rel}")
    for rel in sorted(set(files_b.keys()) - set(files_a.keys())):
        diffs.append(f"Missing file in adapters/: {rel}")
    for rel in sorted(set(files_a.keys()) & set(files_b.keys())):
        if not filecmp.cmp(files_a[rel], files_b[rel], shallow=False):
            diffs.append(f"Out of sync: {rel}")
    return diffs


def sync_all(check_only: bool = False) -> tuple[dict[str, int], list[str]]:
    """Compile into adapters/ or check for drift when check_only=True."""
    if check_only:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp) / "adapters"
            counts = build_into(tmp_dir)
            diffs = trees_match(ADAPTERS_DIR, tmp_dir)
            return counts, diffs

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp) / "adapters"
        counts = build_into(tmp_dir)
        if ADAPTERS_DIR.exists():
            shutil.rmtree(ADAPTERS_DIR)
        shutil.copytree(tmp_dir, ADAPTERS_DIR)
    return counts, []


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile Agent Company core definitions into platform adapters.")
    parser.add_argument("--check", action="store_true", help="Verify adapters/ are up to date without writing files.")
    args = parser.parse_args()

    counts, diffs = sync_all(check_only=args.check)
    if args.check:
        if diffs:
            print("Drift detected between core/packs and adapters/:", file=sys.stderr)
            for d in diffs:
                print(f"  - {d}", file=sys.stderr)
            return 1
        print(f"Sync check PASSED ({counts['agents']} core agents, {counts['skills']} core skills, {counts['packs']} packs).")
        return 0

    print(
        f"Synced {counts['agents']} core agents, {counts['skills']} core skills, "
        f"and {counts['packs']} specialization packs across antigravity, claude, and codex."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
