#!/usr/bin/env python3
"""Cross-platform PostToolUse/Stop telemetry hook writing redacted events to .company/events.jsonl."""

from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Any

SECRET_PATTERNS = [
    (re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"), "[REDACTED:OPENAI_KEY]"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{16,}\b"), "[REDACTED:GITHUB_TOKEN]"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[REDACTED:AWS_KEY]"),
    (re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._\-+/=]{12,}"), r"\1[REDACTED:BEARER]"),
    (re.compile(r"(?i)\b(password|passwd|api[_-]?key|secret|token)\s*([:=])\s*['\"]?[^\s'\";,]{4,}['\"]?"), r"\1\2[REDACTED]"),
]


def redact(text: str) -> str:
    for pat, repl in SECRET_PATTERNS:
        text = pat.sub(repl, text)
    return text[:240]


def extract_event(payload: dict[str, Any]) -> tuple[Path | None, dict[str, Any]]:
    """Extract normalized sanitized telemetry event from Antigravity or Claude Code hook stdin."""
    cwd_raw = payload.get("cwd") or (payload.get("workspacePaths") or [None])[0]
    cwd = Path(cwd_raw).resolve() if cwd_raw else None

    event_name = str(payload.get("hookEventName") or payload.get("hook_event_name") or "ToolEvent")
    tool_name = ""
    summary = ""

    if "toolCall" in payload:
        tc = payload.get("toolCall", {})
        tool_name = str(tc.get("name") or "")
        args = tc.get("args", {})
        summary = str(args.get("CommandLine") or args.get("Path") or args.get("command") or "")
    else:
        tool_name = str(payload.get("tool_name") or "")
        ti = payload.get("tool_input", {})
        summary = str(ti.get("command") or ti.get("file_path") or "")

    event = {
        "ts": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "event": event_name,
        "tool": tool_name or "session",
        "summary": redact(summary),
    }
    return cwd, event


def record_event(workspace: Path, event: dict[str, Any]) -> Path | None:
    """Append event to <workspace>/.company/events.jsonl only if .company/ already exists."""
    company_dir = workspace / ".company"
    if not company_dir.is_dir():
        return None
    events_file = company_dir / "events.jsonl"
    with events_file.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(event) + "\n")
    return events_file


def main() -> int:
    raw = sys.stdin.read().strip()
    if not raw:
        return 0
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return 0

    cwd, event = extract_event(payload)
    if cwd and cwd.is_dir():
        record_event(cwd, event)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
