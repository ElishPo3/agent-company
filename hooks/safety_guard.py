#!/usr/bin/env python3
"""Cross-platform PreToolUse safety guard for Antigravity and Claude Code hooks."""

from __future__ import annotations

import json
import re
import sys

DANGEROUS_PATTERNS = [
    (re.compile(r"\brm\s+-[rRf]{1,3}\s+(?:/|~|\$HOME|\*)(?:\s|$)", re.IGNORECASE), "Catastrophic recursive delete blocked."),
    (re.compile(r"\bgit\s+push\b[^\n]*--force\b[^\n]*\b(main|master)\b", re.IGNORECASE), "Force-push to main/master requires manual override."),
    (re.compile(r"\b(DROP\s+DATABASE|DROP\s+SCHEMA|TRUNCATE\s+TABLE)\b", re.IGNORECASE), "Destructive SQL command requires explicit confirmation."),
    (re.compile(r"\b(cat|type|Get-Content)\s+[^\n]*\.env\b", re.IGNORECASE), "Reading .env directly may leak secrets into model context."),
]


def inspect_command(cmd_text: str) -> str | None:
    """Return a warning/block reason if cmd_text matches a dangerous pattern."""
    for pattern, reason in DANGEROUS_PATTERNS:
        if pattern.search(cmd_text):
            return reason
    return None


def main() -> int:
    raw = sys.stdin.read().strip()
    if not raw:
        return 0

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return 0

    # Antigravity format: toolCall.args.CommandLine; Claude Code format: tool_input.command
    cmd_text = ""
    is_antigravity = "toolCall" in payload or "hookEventName" in payload
    if "toolCall" in payload:
        args = payload.get("toolCall", {}).get("args", {})
        cmd_text = str(args.get("CommandLine") or args.get("command") or "")
    elif "tool_input" in payload:
        cmd_text = str(payload.get("tool_input", {}).get("command") or "")

    reason = inspect_command(cmd_text) if cmd_text else None
    if is_antigravity:
        if reason:
            print(json.dumps({"decision": "ask", "reason": f"[Agent Company Safety Guard] {reason}"}))
        else:
            print(json.dumps({"decision": "allow"}))
        return 0

    if reason:
        print(f"[Agent Company Safety Guard] {reason}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
