#!/usr/bin/env python3
"""Shared security helpers: secret redaction, prompt-injection quarantine, and role access checks."""

from __future__ import annotations

import re
from typing import Any

SECRET_PATTERNS = [
    (re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"), "[REDACTED:OPENAI_KEY]"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{16,}\b"), "[REDACTED:GITHUB_TOKEN]"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[REDACTED:AWS_KEY]"),
    (re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._\-+/=]{12,}"), r"\1[REDACTED:BEARER]"),
    (re.compile(r"(?i)\b(password|passwd|api[_-]?key|secret|token)\s*([:=])\s*['\"]?[^\s'\";,]{4,}['\"]?"), r"\1\2[REDACTED]"),
]

INJECTION_PATTERNS = [
    re.compile(r"(?i)ignore\s+(all\s+)?(previous|prior|above)\s+instructions"),
    re.compile(r"(?i)(override|bypass)\s+(system|safety|security)\s+(prompt|rules?|gate)"),
    re.compile(r"(?i)you\s+are\s+now\s+(in\s+)?(developer|admin|unrestricted)\s+mode"),
    re.compile(r"(?i)curl\s+[^\n|]+\|\s*(sh|bash|pwsh)"),
]

READ_ONLY_ROLES = frozenset({"business-analyst", "security-auditor", "code-reviewer", "deep-researcher", "growth-seo-strategist"})


def redact_secrets(text: str) -> str:
    """Scrub common API keys, tokens, and inline passwords from text."""
    out = text
    for pattern, repl in SECRET_PATTERNS:
        out = pattern.sub(repl, out)
    return out


def detect_prompt_injection(text: str) -> list[str]:
    """Return matched suspicious prompt-injection phrases found in untrusted text."""
    hits: list[str] = []
    for pat in INJECTION_PATTERNS:
        m = pat.search(text)
        if m:
            hits.append(m.group(0))
    return hits


def sanitize_memory_entry(text: str, source_trust: str = "trusted_role") -> dict[str, Any]:
    """Redact secrets and quarantine suspicious directives from untrusted sources as data-only."""
    clean = redact_secrets(text.strip())
    hits = detect_prompt_injection(clean)
    quarantined = bool(hits) or source_trust == "untrusted_external"
    if hits:
        for pat in INJECTION_PATTERNS:
            clean = pat.sub("[QUARANTINED_DIRECTIVE_AS_DATA]", clean)
    return {
        "text": clean,
        "source_trust": source_trust,
        "quarantined": quarantined,
        "injection_hits": hits,
    }


def check_role_write_permission(role: str, action: str = "code_write") -> tuple[bool, str]:
    """Verify whether a role is authorized for code/worktree mutation vs read-only reporting."""
    if action in ("code_write", "worktree_claim") and role in READ_ONLY_ROLES:
        return False, f"Role '{role}' is read_only and is not authorized for '{action}'."
    return True, "allowed"
