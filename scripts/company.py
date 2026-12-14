#!/usr/bin/env python3
"""Agent Company CLI: stack scanner, task router, handoff/memory manager, and Kanban dashboard."""

from __future__ import annotations

import argparse
import datetime as dt
import html
import http.server
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = ROOT / "templates" / "company-workspace"
CORE_DIR = ROOT / "core"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import security_utils
import sync
import worktree_mgr


def detect_project_stack(project_dir: Path) -> dict[str, Any]:
    """Inspect common manifests in project_dir to detect tech stack and verification commands."""
    stack: list[str] = []
    commands: dict[str, str] = {}
    notes: list[str] = []

    pkg_json = project_dir / "package.json"
    if pkg_json.exists():
        try:
            pkg = json.loads(pkg_json.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pkg = {}
        pm = "npm"
        if (project_dir / "pnpm-lock.yaml").exists():
            pm = "pnpm"
        elif (project_dir / "yarn.lock").exists():
            pm = "yarn"
        elif (project_dir / "bun.lockb").exists() or (project_dir / "bun.lock").exists():
            pm = "bun"

        deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
        frameworks = [
            fw
            for fw in ("next", "react", "vue", "svelte", "astro", "express", "fastify", "nestjs", "three")
            if fw in deps
        ]
        stack.append(f"Node.js ({pm})" + (f" + {', '.join(frameworks)}" if frameworks else ""))
        scripts = pkg.get("scripts", {})
        for key in ("test", "build", "lint", "typecheck"):
            if key in scripts:
                commands[key] = f"{pm} run {key}" if pm != "npm" or key != "test" else "npm test"

    pyproject = project_dir / "pyproject.toml"
    requirements = project_dir / "requirements.txt"
    if pyproject.exists() or requirements.exists():
        py_mgr = "uv" if (project_dir / "uv.lock").exists() else ("poetry" if (project_dir / "poetry.lock").exists() else "pip")
        stack.append(f"Python ({py_mgr})")
        if (project_dir / "tests").exists() or (pyproject.exists() and "pytest" in pyproject.read_text(encoding="utf-8", errors="ignore")):
            commands.setdefault("test", "pytest" if (pyproject.exists() and "pytest" in pyproject.read_text(encoding="utf-8", errors="ignore")) else "python -m unittest discover")

    if (project_dir / "go.mod").exists():
        stack.append("Go")
        commands.setdefault("test", "go test ./...")
        commands.setdefault("build", "go build ./...")

    if (project_dir / "Cargo.toml").exists():
        stack.append("Rust")
        commands.setdefault("test", "cargo test")
        commands.setdefault("build", "cargo build")

    if (project_dir / "pubspec.yaml").exists():
        stack.append("Flutter / Dart")
        commands.setdefault("test", "flutter test")

    if (project_dir / "Dockerfile").exists() or (project_dir / "docker-compose.yml").exists() or (project_dir / "compose.yml").exists():
        notes.append("Docker configuration present")

    if (project_dir / ".github" / "workflows").exists():
        notes.append("GitHub Actions CI present")

    if not stack:
        stack.append("General / Undetected")

    return {"stack": stack, "commands": commands, "notes": notes}


def render_project_profile(project_dir: Path, info: dict[str, Any]) -> str:
    """Format detected stack info as concise markdown for .company/project-profile.md."""
    lines = [
        "# Project Profile (Auto-Detected)",
        "",
        f"- **Root:** `{project_dir.name}`",
        f"- **Stack:** {', '.join(info['stack'])}",
    ]
    if info["notes"]:
        lines.append(f"- **Infra:** {', '.join(info['notes'])}")
    lines.extend(["", "## Verification Commands"])
    if info["commands"]:
        for k, v in info["commands"].items():
            lines.append(f"- **{k}:** `{v}`")
    else:
        lines.append("- _No standard test/build scripts auto-detected yet._")
    lines.append("")
    return "\n".join(lines)


def ensure_company_dir(project_dir: Path) -> Path:
    """Ensure .company/ workspace exists without overwriting existing user state."""
    company_dir = project_dir / ".company"
    for src in TEMPLATES_DIR.rglob("*"):
        rel = src.relative_to(TEMPLATES_DIR)
        dest = company_dir / rel
        if src.is_dir():
            dest.mkdir(parents=True, exist_ok=True)
        elif not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
    (company_dir / "specs").mkdir(parents=True, exist_ok=True)
    (company_dir / "handoffs" / "history").mkdir(parents=True, exist_ok=True)
    return company_dir


def cmd_init(args: argparse.Namespace) -> int:
    project_dir = Path(args.project).resolve()
    company_dir = ensure_company_dir(project_dir)
    info = detect_project_stack(project_dir)
    profile_path = company_dir / "project-profile.md"
    profile_path.write_text(render_project_profile(project_dir, info), encoding="utf-8")
    print(f"Initialized {company_dir}")
    print(f"Detected stack: {', '.join(info['stack'])}")
    return 0


def _classify_base(text: str) -> dict[str, Any]:
    """Classify task into Adaptive Level 0-4 from risk, dependencies, and change scope."""
    # Level 4 takes strict precedence: even a 1-line permission or migration change is high-risk.
    l4_signals = (
        "permission",
        "rbac",
        "acl",
        "auth",
        "oauth",
        "jwt",
        "role rule",
        "access control",
        "migration",
        "migrate",
        "schema change",
        "sql injection",
        "xss",
        "idor",
        "csrf",
        "vulnerability",
        "security audit",
        "secret",
        "owasp",
        "payment",
        "stripe",
        "billing",
        "delete rule",
    )
    if any(k in text for k in l4_signals):
        agents = ["system-architect", "backend-engineer", "security-auditor", "qa-engineer", "code-reviewer"]
        if any(k in text for k in ("migration", "migrate", "schema")):
            agents.insert(1, "data-db-engineer")
        return {
            "level_num": 4,
            "level": "Level 4 (High-Risk / Security / Migration)",
            "primary_skill": "security-gate",
            "agents": agents,
            "parallel_allowed": False,
            "risk_flags": ["high-risk", "requires-approval", "requires-rollback-plan"],
            "rationale": "High risk (permissions, auth, migration, or security): requires risk review, rollback plan, and broad verification.",
        }

    # Level 3: independent multi-layer (UI + server) or multi-module split work
    l3_signals = (
        "frontend and backend",
        "ui and server",
        "ui and api",
        "client and server",
        "full-stack",
        "from scratch",
        "multi-tenant",
        "architecture",
        "independent interface and server",
    )
    if any(k in text for k in l3_signals) or (
        any(k in text for k in ("frontend", "ui", "component", "page"))
        and any(k in text for k in ("backend", "api", "server", "endpoint", "database"))
    ):
        return {
            "level_num": 3,
            "level": "Level 3 (Parallel Multi-Layer)",
            "primary_skill": "spec-to-delivery",
            "agents": [
                "ceo-orchestrator",
                "system-architect",
                "backend-engineer",
                "frontend-engineer",
                "qa-engineer",
                "code-reviewer",
            ],
            "parallel_allowed": True,
            "risk_flags": ["cross-layer-dependencies", "include-coordination-cost"],
            "rationale": "Independent UI and server changes: define contract, split parallel work, and verify integrated result.",
        }

    # Level 0: pure question / explanation / single-fact lookup with no edit intent
    edit_verbs = ("add", "create", "fix", "change", "update", "modify", "implement", "build", "remove", "delete", "refactor", "write", "optimize")
    question_starts = ("what ", "why ", "how ", "where ", "explain ", "summarize ", "show ", "list ", "describe ")
    if (text.strip().endswith("?") or text.startswith(question_starts)) and not any(v in text for v in edit_verbs):
        return {
            "level_num": 0,
            "level": "Level 0 (Direct Answer)",
            "primary_skill": "context-hygiene",
            "agents": [],
            "parallel_allowed": False,
            "risk_flags": [],
            "rationale": "Question answerable from existing context or a single targeted fact lookup; zero subagents needed.",
        }

    # Level 1: low-risk isolated tweak (button color, typo, label, single doc, SEO tag)
    if any(k in text for k in ("seo", "sitemap", "meta tags", "open graph", "landing copy", "analytics event")):
        return {
            "level_num": 1,
            "level": "Level 1 (Isolated Growth/SEO)",
            "primary_skill": "company-dispatch",
            "agents": ["growth-seo-strategist"],
            "parallel_allowed": False,
            "risk_flags": [],
            "rationale": "Isolated SEO/metadata update with targeted verification.",
        }

    if any(k in text for k in ("readme", "changelog", "api docs", "documentation", "onboarding guide")):
        return {
            "level_num": 1,
            "level": "Level 1 (Isolated Docs)",
            "primary_skill": "company-dispatch",
            "agents": ["tech-writer"],
            "parallel_allowed": False,
            "risk_flags": [],
            "rationale": "Isolated documentation change verified against code.",
        }

    if any(k in text for k in ("button color", "color", "typo", "rename variable", "fix label", "small css", "padding", "copy tweak")):
        specialist = "frontend-engineer" if any(k in text for k in ("button", "color", "css", "ui", "label", "padding")) else "backend-engineer"
        return {
            "level_num": 1,
            "level": "Level 1 (Isolated Tweak)",
            "primary_skill": "company-dispatch",
            "agents": [specialist],
            "parallel_allowed": False,
            "risk_flags": [],
            "rationale": "Low-risk isolated edit; single specialist implements and runs targeted check.",
        }

    # Level 2: bounded feature, bug triage, refactor, or performance tuning
    if any(k in text for k in ("slow", "latency", "n+1", "bundle size", "memory leak", "optimize performance", "benchmark", "profiling")):
        return {
            "level_num": 2,
            "level": "Level 2 (Performance Tuning)",
            "primary_skill": "context-hygiene",
            "agents": ["performance-optimizer", "qa-engineer"],
            "parallel_allowed": False,
            "risk_flags": ["benchmark-required"],
            "rationale": "Bounded performance optimization requiring measurement and regression check.",
        }

    if any(k in text for k in ("bug", "crash", "failing test", "500 error", "exception", "traceback", "broken", "regression")):
        return {
            "level_num": 2,
            "level": "Level 2 (Incident Debug)",
            "primary_skill": "incident-debug",
            "agents": ["deep-researcher", "backend-engineer", "qa-engineer"],
            "parallel_allowed": False,
            "risk_flags": ["regression-test-required"],
            "rationale": "Bug fix requires deterministic reproduction and regression test.",
        }

    if any(k in text for k in ("refactor", "dead code", "clean up", "simplify module", "tech debt")):
        return {
            "level_num": 2,
            "level": "Level 2 (Refactoring)",
            "primary_skill": "company-dispatch",
            "agents": ["refactoring-specialist", "qa-engineer"],
            "parallel_allowed": False,
            "risk_flags": ["behavior-preservation"],
            "rationale": "Bounded refactoring verified against existing test suite.",
        }

    return {
        "level_num": 2,
        "level": "Level 2 (Standard Feature)",
        "primary_skill": "spec-to-delivery",
        "agents": ["product-manager", "backend-engineer", "qa-engineer"],
        "parallel_allowed": False,
        "risk_flags": ["edge-case-tests"],
        "rationale": "Scoped feature (e.g., list filter): short plan, implementation, and edge-case tests.",
    }


def _attach_model_advice(plan: dict[str, Any]) -> dict[str, Any]:
    """Attach recommended model tier & reasoning effort without claiming auto-switching in main chat."""
    lvl = plan["final_level"]
    if lvl <= 1:
        tier, effort = "light", "low"
    elif lvl <= 3:
        tier, effort = "balanced", "medium"
    else:
        tier, effort = "frontier", "high"
    plan["recommended_tier"] = tier
    plan["recommended_effort"] = effort
    plan["auto_model_switching"] = "subagents_only_advisory_main_session"
    return plan


def dispatch_task(prompt: str, risk_signal: str = "") -> dict[str, Any]:
    """Classify task level (0-4) and apply dynamic escalation if new risk_signal arises."""
    base = _classify_base(prompt.lower())
    initial_level = base["level_num"]

    if risk_signal.strip():
        escalated_plan = _classify_base(f"{prompt} {risk_signal}".lower())
        if escalated_plan["level_num"] > initial_level:
            escalated_plan["initial_level"] = initial_level
            escalated_plan["final_level"] = escalated_plan["level_num"]
            escalated_plan["escalated"] = True
            escalated_plan["escalation_reason"] = risk_signal.strip()
            return _attach_model_advice(escalated_plan)

    base["initial_level"] = initial_level
    base["final_level"] = initial_level
    base["escalated"] = False
    base["escalation_reason"] = ""
    return _attach_model_advice(base)


def assess_drift(planned_files: list[str], actual_files: list[str], failed_attempts: int = 0) -> dict[str, Any]:
    """Detect scope creep, unexpected sensitive touches, or repeated failures early."""
    planned_set = {p.strip().replace("\\", "/") for p in planned_files if p.strip()}
    actual_set = {a.strip().replace("\\", "/") for a in actual_files if a.strip()}
    unplanned = sorted(actual_set - planned_set) if planned_set else []

    sensitive_markers = ("auth", "permission", "rbac", "migration", "schema", ".env", "secret", "billing", "payment")
    unexpected_sensitive = [f for f in unplanned if any(m in f.lower() for m in sensitive_markers)]

    reasons: list[str] = []
    if failed_attempts >= 2:
        reasons.append(f"Repeated failures ({failed_attempts} >= 2): stop editing and isolate root cause.")
    if unexpected_sensitive:
        reasons.append(f"Unexpected sensitive files touched ({', '.join(unexpected_sensitive)}): escalate to Level 4.")
    elif unplanned:
        reasons.append(f"Scope drift beyond planned files ({', '.join(unplanned)}): verify intent before continuing.")

    return {
        "drift_detected": bool(reasons),
        "action": "stop_and_realign" if reasons else "continue",
        "escalate_to_level": 4 if unexpected_sensitive else None,
        "unplanned_files": unplanned,
        "unexpected_sensitive_files": unexpected_sensitive,
        "failed_attempts": failed_attempts,
        "reasons": reasons,
    }


def cmd_drift_check(args: argparse.Namespace) -> int:
    planned = [x.strip() for x in args.planned_files.split(",") if x.strip()]
    actual = [x.strip() for x in args.actual_files.split(",") if x.strip()]
    res = assess_drift(planned, actual, failed_attempts=args.failed_attempts)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Action: {res['action']} (drift_detected={res['drift_detected']})")
        for r in res["reasons"]:
            print(f"  - {r}")
    return 1 if res["drift_detected"] else 0


def cmd_dispatch(args: argparse.Namespace) -> int:
    result = dispatch_task(args.task, risk_signal=args.risk_signal)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        lvl_note = (
            f"{result['initial_level']} -> {result['final_level']} ({result['escalation_reason']})"
            if result["escalated"]
            else f"{result['final_level']}"
        )
        print(f"Level:       {result['level']} [Adaptive: {lvl_note}]")
        print(f"Skill:       {result['primary_skill']}")
        print(f"ModelHint:   tier={result['recommended_tier']}, effort={result['recommended_effort']} ({result['auto_model_switching']})")
        print(f"Parallel:    {result['parallel_allowed']}")
        print(f"Agents:      {' -> '.join(result['agents']) if result['agents'] else 'direct-answer (0 subagents)'}")
        print(f"Reason:      {result['rationale']}")
    return 0


def cmd_handoff(args: argparse.Namespace) -> int:
    project_dir = Path(args.project).resolve()
    company_dir = ensure_company_dir(project_dir)
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S")

    def _clean(val: str) -> str:
        return security_utils.sanitize_memory_entry(val, source_trust=args.source_trust)["text"]

    files_val = _clean(args.files) if args.files else "none - read-only"
    decisions_lines = "\n".join(
        f"  - {_clean(d)}" for d in (args.decisions or "None recorded").split(";") if d.strip()
    )
    level_str = f"{args.initial_level} -> {args.final_level}" if args.initial_level != args.final_level else str(args.final_level)
    packet = "\n".join(
        [
            f"## Handoff: {args.from_role} -> {args.to_role}",
            f"- **Timestamp:** {now}",
            f"- **Trust:** {args.source_trust}",
            f"- **Level:** {level_str}",
            f"- **Goal:** {_clean(args.task)}",
            f"- **Status:** {args.status}",
            f"- **Acceptance Criteria:** {_clean(args.criteria) if args.criteria else 'See referenced spec/tests'}",
            f"- **Last Decision Rationale:** {_clean(args.rationale) if args.rationale else 'Aligned with project profile'}",
            f"- **Modified Files:** {files_val}",
            "- **Decisions / Findings:**",
            decisions_lines,
            f"- **Known Issue:** {_clean(args.known_issue) if args.known_issue else 'none'}",
            f"- **Test Command / Verification:** {_clean(args.verify) if args.verify else 'pending'}",
            f"- **Next Action:** {_clean(args.next_action)}",
            f"- **Reference Files:** {_clean(args.refs) if args.refs else 'none'}",
            f"- **Blockers / Open Questions:** {_clean(args.blockers) if args.blockers else 'none'}",
            "",
        ]
    )
    approx_tokens = max(1, int(len(packet.split()) * 1.3))
    packet += f"<!-- handoff_approx_tokens: {approx_tokens} -->\n"

    latest = company_dir / "handoffs" / "latest.md"
    latest.write_text(packet, encoding="utf-8")
    history_file = company_dir / "handoffs" / "history" / f"{stamp}-{args.from_role}-to-{args.to_role}.md"
    history_file.write_text(packet, encoding="utf-8")
    print(f"Wrote handoff -> {latest}")
    return 0


def cmd_memory(args: argparse.Namespace) -> int:
    project_dir = Path(args.project).resolve()
    company_dir = ensure_company_dir(project_dir)
    today = dt.date.today().isoformat()
    target = company_dir / "memory" / ("decisions.md" if args.type == "decision" else "pitfalls.md")

    sanitized_title = security_utils.sanitize_memory_entry(args.title, source_trust=args.source_trust)
    sanitized_note = security_utils.sanitize_memory_entry(args.note, source_trust=args.source_trust)
    trust_tag = f"{args.source_trust} (quarantined)" if sanitized_note["quarantined"] else args.source_trust

    existing = target.read_text(encoding="utf-8") if target.exists() else ""
    if args.supersedes and f"## " in existing:
        existing = existing.replace(f"— {args.supersedes}", f"— {args.supersedes} [STALE - superseded {today}]")

    if args.type == "decision":
        entry = (
            f"\n## {today} — {sanitized_title['text']}\n"
            f"- **Decision:** {sanitized_note['text']}\n"
            f"- **Owner:** `{args.owner}` | **Source Trust:** `{trust_tag}`\n"
        )
    else:
        entry = (
            f"\n## {today} — {sanitized_title['text']}\n"
            f"- **Root Cause / Fix:** {sanitized_note['text']}\n"
            f"- **Files:** {security_utils.redact_secrets(args.files) or 'n/a'} | **Source Trust:** `{trust_tag}`\n"
        )

    target.write_text(existing.rstrip() + "\n" + entry, encoding="utf-8")
    print(f"Appended {args.type} -> {target}")
    return 0


def _extract_memory_sections(md_text: str, query_terms: list[str]) -> list[str]:
    """Extract non-stale memory sections matching query_terms (or all recent non-stale if query empty)."""
    sections = re.split(r"(?=^## )", md_text, flags=re.MULTILINE)
    kept: list[str] = []
    for sec in sections:
        s = sec.strip()
        if not s.startswith("## ") or "[STALE" in s:
            continue
        if not query_terms or any(term in s.lower() for term in query_terms):
            kept.append(s)
    return kept[-8:]


def cmd_compact(args: argparse.Namespace) -> int:
    """Build 3-tier memory snapshot (Current State + Task Context + Indexed Archive) & resume prompt."""
    project_dir = Path(args.project).resolve()
    company_dir = ensure_company_dir(project_dir)

    # Tier 3 archive rotation: events.jsonl and old handoff history
    archived_events = 0
    events_file = company_dir / "events.jsonl"
    archive_dir = company_dir / "archive"
    archive_dir.mkdir(parents=True, exist_ok=True)
    if events_file.exists():
        lines = [ln for ln in events_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if len(lines) > args.keep_events:
            old_lines = lines[:-args.keep_events]
            keep_lines = lines[-args.keep_events:]
            with (archive_dir / "events-archive.jsonl").open("a", encoding="utf-8") as af:
                af.write("\n".join(old_lines) + "\n")
            events_file.write_text("\n".join(keep_lines) + "\n", encoding="utf-8")
            archived_events = len(old_lines)

    hist_dir = company_dir / "handoffs" / "history"
    hist_files = sorted(hist_dir.glob("*.md"))
    archived_handoffs = 0
    if len(hist_files) > 10:
        hist_archive = archive_dir / "handoffs"
        hist_archive.mkdir(parents=True, exist_ok=True)
        for old_hf in hist_files[:-10]:
            shutil.move(str(old_hf), str(hist_archive / old_hf.name))
            archived_handoffs += 1

    # Tier 2: Task Context (relevant decisions & non-stale pitfalls)
    query_terms = [t.strip().lower() for t in re.split(r"[\s,;]+", args.query) if len(t.strip()) >= 2]
    decisions_md = (company_dir / "memory" / "decisions.md").read_text(encoding="utf-8") if (company_dir / "memory" / "decisions.md").exists() else ""
    pitfalls_md = (company_dir / "memory" / "pitfalls.md").read_text(encoding="utf-8") if (company_dir / "memory" / "pitfalls.md").exists() else ""

    rel_decisions = _extract_memory_sections(decisions_md, query_terms)
    rel_pitfalls = _extract_memory_sections(pitfalls_md, query_terms)

    ctx_dir = company_dir / "context"
    ctx_dir.mkdir(parents=True, exist_ok=True)
    active_ctx = "\n".join(
        [
            "# Tier 2 — Task Context (Filtered, Non-Stale)",
            f"- **Filter Query:** {args.query or '(all active non-stale entries)'}",
            "",
            "## Relevant Decisions",
            *([*rel_decisions] if rel_decisions else ["- None matched"]),
            "",
            "## Relevant Pitfalls",
            *([*rel_pitfalls] if rel_pitfalls else ["- None matched"]),
            "",
        ]
    )
    (ctx_dir / "active-context.md").write_text(active_ctx, encoding="utf-8")

    # Tier 1 + Resume Prompt
    latest_handoff = (company_dir / "handoffs" / "latest.md").read_text(encoding="utf-8").strip() if (company_dir / "handoffs" / "latest.md").exists() else "No handoff recorded."
    resume_prompt = "\n".join(
        [
            "# Agent Company Resume Prompt (3-Tier Memory)",
            "",
            "Read `.company/project-profile.md` and `.company/context/active-context.md` (Tier 2),",
            "and treat `.company/archive/` as Tier 3 history only if deeper lookup is required.",
            "",
            "## Tier 1 — Current State",
            latest_handoff,
            "",
        ]
    )
    resume_path = company_dir / "resume-prompt.md"
    resume_path.write_text(resume_prompt, encoding="utf-8")
    print(f"Compacted 3-tier memory -> {resume_path} (archived_events={archived_events}, archived_handoffs={archived_handoffs})")
    return 0


def cmd_worktree(args: argparse.Namespace) -> int:
    project_dir = Path(args.project).resolve()
    ensure_company_dir(project_dir)

    if args.wt_action == "create":
        files = [f.strip() for f in args.files.split(",") if f.strip()]
        try:
            claim = worktree_mgr.create_worktree_claim(project_dir, args.role, files, ttl_seconds=args.ttl)
        except (PermissionError, RuntimeError, ValueError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        print(json.dumps(claim, indent=2))
        return 0
    if args.wt_action == "list":
        print(json.dumps(worktree_mgr.list_claims(project_dir), indent=2))
        return 0
    if args.wt_action == "recover":
        rec = worktree_mgr.recover_stale_claims(project_dir, force_role=args.role)
        print(json.dumps({"recovered": rec}, indent=2))
        return 0
    if args.wt_action == "merge":
        try:
            res = worktree_mgr.merge_worktree(project_dir, args.role, test_cmd=args.test_cmd)
        except ValueError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        print(json.dumps(res, indent=2))
        return 0 if res.get("merged") else 1
    return 1


def cmd_status(args: argparse.Namespace) -> int:
    project_dir = Path(args.project).resolve()
    company_dir = project_dir / ".company"
    if not company_dir.exists():
        print(f"No .company/ directory found at {project_dir}. Run: python scripts/company.py init --project \"{project_dir}\"")
        return 1

    for title, rel in (
        ("PROJECT PROFILE", "project-profile.md"),
        ("TASK BOARD", "board.md"),
        ("LATEST HANDOFF", "handoffs/latest.md"),
    ):
        p = company_dir / rel
        if p.exists():
            print(f"=== {title} ===")
            print(p.read_text(encoding="utf-8").strip())
            print()
    return 0


def cmd_new_agent(args: argparse.Namespace) -> int:
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,40}", args.name):
        print("Error: --name must be lowercase kebab-case (a-z, 0-9, hyphens).", file=sys.stderr)
        return 1

    dept_dir = CORE_DIR / "agents" / args.department
    dept_dir.mkdir(parents=True, exist_ok=True)
    agent_path = dept_dir / f"{args.name}.md"
    if agent_path.exists():
        print(f"Error: {agent_path} already exists.", file=sys.stderr)
        return 1

    collabs = ", ".join(c.strip() for c in args.collaborates_with.split(",") if c.strip())
    title_name = args.name.replace("-", " ").title()
    content = "\n".join(
        [
            "---",
            f"name: {args.name}",
            f"department: {args.department}",
            f"description: {args.description}",
            f"reasoning_tier: {args.tier}",
            f"tools_profile: {args.profile}",
            f"reports_to: {args.reports_to}",
            f"collaborates_with: [{collabs}]",
            "---",
            "",
            f"You are the **{title_name}** of Agent Company.",
            "",
            "## Responsibilities",
            f"1. {args.description}",
            "2. Follow `.company/board.md` and emit compact handoffs via `handoff-protocol`.",
            "3. Verify outputs before reporting completion.",
            "",
        ]
    )
    agent_path.write_text(content, encoding="utf-8")
    print(f"Created agent: {agent_path}")
    if not args.no_sync:
        counts = sync.sync_all()
        print(f"Resynced {counts['agents']} agents across all platforms.")
    return 0


def parse_board_columns(board_md: str) -> dict[str, list[str]]:
    """Extract markdown checklist items grouped by ### Heading."""
    columns: dict[str, list[str]] = {"Backlog": [], "In Progress": [], "Review & QA": [], "Done": []}
    current: str | None = None
    for line in board_md.splitlines():
        stripped = line.strip()
        if stripped.startswith("### "):
            heading = stripped[4:].strip()
            columns.setdefault(heading, [])
            current = heading
        elif current and stripped.startswith("- ["):
            columns[current].append(stripped[5:].strip())
    return columns


def build_dashboard_html(project_dir: Path) -> str:
    """Render a self-contained HTML dashboard for .company/ state."""
    company_dir = project_dir / ".company"
    board_md = (company_dir / "board.md").read_text(encoding="utf-8") if (company_dir / "board.md").exists() else ""
    handoff_md = (company_dir / "handoffs" / "latest.md").read_text(encoding="utf-8") if (company_dir / "handoffs" / "latest.md").exists() else "No handoffs yet."
    profile_md = (company_dir / "project-profile.md").read_text(encoding="utf-8") if (company_dir / "project-profile.md").exists() else "Run `company.py init` to scan project stack."
    decisions_md = (company_dir / "memory" / "decisions.md").read_text(encoding="utf-8") if (company_dir / "memory" / "decisions.md").exists() else ""
    pitfalls_md = (company_dir / "memory" / "pitfalls.md").read_text(encoding="utf-8") if (company_dir / "memory" / "pitfalls.md").exists() else ""

    events_file = company_dir / "events.jsonl"
    events_lines = []
    if events_file.exists():
        for raw_ln in events_file.read_text(encoding="utf-8").splitlines()[-15:]:
            if not raw_ln.strip():
                continue
            try:
                ev = json.loads(raw_ln)
                events_lines.append(f"[{ev.get('ts','')}] {ev.get('event','')} · {ev.get('tool','')} :: {ev.get('summary','')}")
            except json.JSONDecodeError:
                continue
    events_text = "\n".join(events_lines) if events_lines else "No live hook events recorded yet."

    claims = worktree_mgr.list_claims(project_dir)
    claims_text = "\n".join(
        f"{c['role']} [{c['status']}] branch={c['branch']} files={','.join(c['files'])}" for c in claims
    ) if claims else "No active worktree claims."

    columns = parse_board_columns(board_md)
    agents = sync.load_agents()

    col_html = []
    for col_name, items in columns.items():
        li = "".join(f"<li>{html.escape(item)}</li>" for item in items) or "<li class='muted'>Empty</li>"
        col_html.append(f"<div class='col'><h3>{html.escape(col_name)}</h3><ul>{li}</ul></div>")

    roster_html = "".join(
        f"<div class='chip'><strong>{html.escape(a['meta']['name'])}</strong><span>{html.escape(a['meta']['department'])} · {html.escape(a['meta']['reasoning_tier'])}</span></div>"
        for a in agents
    )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>Agent Company — {html.escape(project_dir.name)}</title>
<style>
  :root {{ --bg:#0b0f19; --card:#131a2a; --border:#23304c; --text:#e5ecf6; --muted:#8ea0c0; --accent:#5eead4; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:system-ui,-apple-system,sans-serif; background:var(--bg); color:var(--text); padding:24px; }}
  h1,h2,h3 {{ margin:0 0 10px; }}
  .sub {{ color:var(--muted); margin-bottom:20px; font-size:14px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:14px; margin-bottom:20px; }}
  .col,.panel {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:14px; }}
  .col h3 {{ font-size:14px; color:var(--accent); text-transform:uppercase; letter-spacing:.05em; }}
  ul {{ margin:0; padding-left:18px; line-height:1.6; font-size:14px; }}
  .muted {{ color:var(--muted); list-style:none; margin-left:-18px; }}
  pre {{ white-space:pre-wrap; font-family:ui-monospace,Consolas,monospace; font-size:13px; color:#cbd5e1; margin:0; line-height:1.5; }}
  .two {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(320px,1fr)); gap:14px; margin-bottom:20px; }}
  .roster {{ display:flex; flex-wrap:wrap; gap:8px; }}
  .chip {{ background:#0f1626; border:1px solid var(--border); border-radius:8px; padding:6px 10px; font-size:12px; display:flex; flex-direction:column; }}
  .chip span {{ color:var(--muted); font-size:11px; }}
</style>
</head>
<body>
  <h1>Agent Company Dashboard</h1>
  <div class="sub">Workspace: {html.escape(str(project_dir))} · Standalone or Cross-Session State</div>
  <div class="grid">{''.join(col_html)}</div>
  <div class="two">
    <div class="panel"><h2>Latest Handoff</h2><pre>{html.escape(handoff_md)}</pre></div>
    <div class="panel"><h2>Project Profile</h2><pre>{html.escape(profile_md)}</pre></div>
  </div>
  <div class="two">
    <div class="panel"><h2>Live Hook Event Timeline</h2><pre>{html.escape(events_text)}</pre></div>
    <div class="panel"><h2>Parallel Worktree Claims</h2><pre>{html.escape(claims_text)}</pre></div>
  </div>
  <div class="two">
    <div class="panel"><h2>Memory: Decisions</h2><pre>{html.escape(decisions_md)}</pre></div>
    <div class="panel"><h2>Memory: Pitfalls</h2><pre>{html.escape(pitfalls_md)}</pre></div>
  </div>
  <div class="panel"><h2>Active Roster ({len(agents)} Roles)</h2><div class="roster">{roster_html}</div></div>
</body>
</html>
"""


def cmd_dashboard(args: argparse.Namespace) -> int:
    project_dir = Path(args.project).resolve()
    ensure_company_dir(project_dir)
    out_file = project_dir / ".company" / "dashboard.html"
    out_file.write_text(build_dashboard_html(project_dir), encoding="utf-8")
    if args.once:
        print(f"Generated dashboard -> {out_file}")
        return 0

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            body = build_dashboard_html(project_dir).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *log_args: Any) -> None:
            return

    server = http.server.HTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Serving Agent Company dashboard at http://127.0.0.1:{args.port} (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped dashboard server.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="company", description="Agent Company CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Scan project stack and initialize .company/")
    p_init.add_argument("--project", default=".", help="Target project directory")
    p_init.set_defaults(func=cmd_init)

    p_status = sub.add_parser("status", help="Show .company/ profile, board, and latest handoff")
    p_status.add_argument("--project", default=".", help="Target project directory")
    p_status.set_defaults(func=cmd_status)

    p_disp = sub.add_parser("dispatch", help="Classify task (Level 0-4) and recommend agent pipeline")
    p_disp.add_argument("task", help="Task description")
    p_disp.add_argument("--risk-signal", default="", help="Newly discovered risk/dependency to test escalation")
    p_disp.add_argument("--json", action="store_true", help="Output JSON")
    p_disp.set_defaults(func=cmd_dispatch)

    p_drift = sub.add_parser("drift-check", help="Check for scope creep, unexpected sensitive files, or repeated failures")
    p_drift.add_argument("--planned-files", default="", help="Comma-separated planned file paths")
    p_drift.add_argument("--actual-files", default="", help="Comma-separated modified file paths")
    p_drift.add_argument("--failed-attempts", type=int, default=0, help="Consecutive failed attempts")
    p_drift.add_argument("--json", action="store_true", help="Output JSON")
    p_drift.set_defaults(func=cmd_drift_check)

    p_ho = sub.add_parser("handoff", help="Write standardized 300-500 token handoff packet to .company/handoffs/")
    p_ho.add_argument("--project", default=".", help="Target project directory")
    p_ho.add_argument("--from", dest="from_role", required=True)
    p_ho.add_argument("--to", dest="to_role", required=True)
    p_ho.add_argument("--task", required=True)
    p_ho.add_argument("--status", default="ready", choices=["ready", "blocked", "needs-review"])
    p_ho.add_argument("--initial-level", type=int, default=2)
    p_ho.add_argument("--final-level", type=int, default=2)
    p_ho.add_argument("--criteria", default="")
    p_ho.add_argument("--rationale", default="")
    p_ho.add_argument("--known-issue", default="")
    p_ho.add_argument("--refs", default="")
    p_ho.add_argument("--files", default="")
    p_ho.add_argument("--decisions", default="")
    p_ho.add_argument("--verify", default="")
    p_ho.add_argument("--next", dest="next_action", required=True)
    p_ho.add_argument("--blockers", default="none")
    p_ho.add_argument("--source-trust", default="trusted_role", choices=["trusted_role", "untrusted_external"])
    p_ho.set_defaults(func=cmd_handoff)

    p_mem = sub.add_parser("memory", help="Record a decision or pitfall in .company/memory/")
    p_mem.add_argument("--project", default=".", help="Target project directory")
    p_mem.add_argument("--type", required=True, choices=["decision", "pitfall"])
    p_mem.add_argument("--title", required=True)
    p_mem.add_argument("--note", required=True)
    p_mem.add_argument("--owner", default="ceo-orchestrator")
    p_mem.add_argument("--files", default="")
    p_mem.add_argument("--source-trust", default="trusted_role", choices=["trusted_role", "untrusted_external"])
    p_mem.add_argument("--supersedes", default="", help="Mark an older entry title as [STALE]")
    p_mem.set_defaults(func=cmd_memory)

    p_cmp = sub.add_parser("compact", help="Build 3-tier memory snapshot and rotate old events/handoffs")
    p_cmp.add_argument("--project", default=".", help="Target project directory")
    p_cmp.add_argument("--query", default="", help="Filter Tier 2 active context by keywords/files")
    p_cmp.add_argument("--keep-events", type=int, default=50)
    p_cmp.set_defaults(func=cmd_compact)

    p_wt = sub.add_parser("worktree", help="Manage parallel git worktrees and file ownership claims")
    p_wt.add_argument("wt_action", choices=["create", "list", "recover", "merge"])
    p_wt.add_argument("--project", default=".", help="Target project directory")
    p_wt.add_argument("--role", default="")
    p_wt.add_argument("--files", default="")
    p_wt.add_argument("--ttl", type=int, default=1800)
    p_wt.add_argument("--test-cmd", default="")
    p_wt.set_defaults(func=cmd_worktree)

    p_new = sub.add_parser("new-agent", help="Create a new canonical agent role and resync")
    p_new.add_argument("--name", required=True)
    p_new.add_argument("--department", required=True, choices=["executive", "engineering", "quality", "research", "growth"])
    p_new.add_argument("--description", required=True)
    p_new.add_argument("--tier", default="medium", choices=["light", "medium", "high"])
    p_new.add_argument("--profile", default="write", choices=["read_only", "write", "full"])
    p_new.add_argument("--reports-to", default="ceo-orchestrator")
    p_new.add_argument("--collaborates-with", default="ceo-orchestrator,qa-engineer,code-reviewer")
    p_new.add_argument("--no-sync", action="store_true")
    p_new.set_defaults(func=cmd_new_agent)

    p_dash = sub.add_parser("dashboard", help="Serve or export .company/ Kanban HTML dashboard")
    p_dash.add_argument("--project", default=".", help="Target project directory")
    p_dash.add_argument("--port", type=int, default=8765)
    p_dash.add_argument("--once", action="store_true", help="Write .company/dashboard.html and exit")
    p_dash.set_defaults(func=cmd_dashboard)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
