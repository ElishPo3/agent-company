"""Pre-written acceptance test for S1 (Level 1: badge color change to #0d9488)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

SANDBOX = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "sandbox_app"
sys.path.insert(0, str(SANDBOX))

from tasks import PRIORITY_COLORS, TaskStore, render_task_card


class TestS1Acceptance(unittest.TestCase):
    def test_medium_badge_is_teal(self) -> None:
        self.assertEqual(PRIORITY_COLORS["medium"].lower(), "#0d9488")
        t = TaskStore().add("Color test", priority="medium")
        self.assertIn("#0d9488", render_task_card(t).lower())


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestS1Acceptance)
    res = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(0 if res.wasSuccessful() else 1)
