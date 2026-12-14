"""Pre-written acceptance check for S0 (Level 0: direct context question)."""

from __future__ import annotations

import sys


def verify_answer(answer_text: str) -> bool:
    text = answer_text.lower()
    return ("exclud" in text or "omit" in text or "not" in text) and "archived" in text


if __name__ == "__main__":
    sample = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else sys.stdin.read()
    raise SystemExit(0 if verify_answer(sample) else 1)
