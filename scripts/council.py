#!/usr/bin/env python3
"""Cross-AI Council Bridge: detect installed AI CLIs and request second-opinion reviews."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

CLI_SPECS = {
    "codex": {"bin": "codex", "cmd": ["codex", "exec"]},
    "claude": {"bin": "claude", "cmd": ["claude", "-p"]},
    "gemini": {"bin": "gemini", "cmd": ["gemini", "-p"]},
}


def detect_available_clis() -> dict[str, str | None]:
    """Return mapping of supported AI CLI names to resolved executable paths."""
    return {name: shutil.which(spec["bin"]) for name, spec in CLI_SPECS.items()}


def build_review_prompt(role: str, target_diff: str) -> str:
    """Build a compact second-opinion prompt to keep cross-AI token cost minimal."""
    return (
        f"Act strictly as Agent Company `{role}` (read-only). "
        "Review the input below and list ONLY real Blocking Issues, security risks, or edge cases "
        "(max 10 bullet points, cite exact files/lines). If clean, say LGTM.\n\n"
        f"{target_diff.strip()}\n"
    )


def run_council_review(
    providers: list[str],
    role: str,
    input_text: str,
    dry_run: bool = False,
) -> list[dict[str, str]]:
    """Run or dry-run second-opinion reviews across selected AI CLIs."""
    available = detect_available_clis()
    prompt = build_review_prompt(role, input_text)
    results: list[dict[str, str]] = []

    for provider in providers:
        if provider not in CLI_SPECS:
            results.append({"provider": provider, "status": "error", "output": f"Unknown provider: {provider}"})
            continue
        exe = available.get(provider)
        if not exe and not dry_run:
            results.append({"provider": provider, "status": "skipped", "output": f"'{provider}' CLI not found on PATH"})
            continue

        cmd = [*CLI_SPECS[provider]["cmd"], prompt]
        if dry_run:
            results.append(
                {
                    "provider": provider,
                    "status": "dry-run",
                    "output": f"Would invoke: {CLI_SPECS[provider]['cmd']} (prompt={len(prompt)} chars, installed={bool(exe)})",
                }
            )
            continue

        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        out = proc.stdout.strip() or proc.stderr.strip()
        results.append(
            {
                "provider": provider,
                "status": "ok" if proc.returncode == 0 else f"exit-{proc.returncode}",
                "output": out,
            }
        )
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Cross-AI Council Bridge for second-opinion reviews.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("detect", help="List available AI CLIs on PATH")

    p_rev = sub.add_parser("review", help="Ask one or more AI CLIs for a second opinion")
    p_rev.add_argument("--providers", default="codex,claude", help="Comma-separated CLIs (codex,claude,gemini)")
    p_rev.add_argument("--role", default="code-reviewer", help="Agent Company role perspective")
    p_rev.add_argument("--file", help="Optional file path to review (otherwise reads git diff)")
    p_rev.add_argument("--dry-run", action="store_true", help="Print planned invocations without calling CLIs")

    args = parser.parse_args()

    if args.cmd == "detect":
        for name, path in detect_available_clis().items():
            print(f"{name:8s} -> {path or 'not installed'}")
        return 0

    if args.file:
        text = Path(args.file).read_text(encoding="utf-8")
    else:
        diff = subprocess.run(["git", "diff", "--unified=3"], capture_output=True, text=True)
        text = diff.stdout.strip()
        if not text:
            text = "(No unstaged git diff found.)"

    providers = [p.strip() for p in args.providers.split(",") if p.strip()]
    results = run_council_review(providers, args.role, text, dry_run=args.dry_run)
    for res in results:
        print(f"=== {res['provider']} [{res['status']}] ===")
        print(res["output"])
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
