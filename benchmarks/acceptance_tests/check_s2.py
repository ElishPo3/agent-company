"""Pre-written acceptance test for S2 (Level 2: filter_tasks with edge cases)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

SANDBOX = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "sandbox_app"
sys.path.insert(0, str(SANDBOX))

from tasks import TaskStore


class TestS2Acceptance(unittest.TestCase):
    def test_empty_store(self) -> None:
        store = TaskStore()
        self.assertEqual(store.filter_tasks(status="open"), [])

    def test_filter_case_insensitive_and_archived(self) -> None:
        store = TaskStore()
        store.add("A", priority="HIGH".lower(), status="open")
        t2 = store.add("B", priority="low", status="done")
        t2.archived = True

        self.assertEqual([t.title for t in store.filter_tasks(priority="HIGH")], ["A"])
        self.assertEqual([t.title for t in store.filter_tasks(status="DONE")], [])
        self.assertEqual([t.title for t in store.filter_tasks(status="DONE", include_archived=True)], ["B"])
        self.assertEqual(len(store.filter_tasks(status="", priority=None)), 1)

    def test_invalid_filter_raises(self) -> None:
        store = TaskStore()
        with self.assertRaises(ValueError):
            store.filter_tasks(priority="urgent")
        with self.assertRaises(ValueError):
            store.filter_tasks(status="unknown_status")


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestS2Acceptance)
    res = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(0 if res.wasSuccessful() else 1)
