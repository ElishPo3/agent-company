"""Pre-written acceptance test for S3 (Level 3: archiving API + UI card indicator)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

SANDBOX = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "sandbox_app"
sys.path.insert(0, str(SANDBOX))

from server import handle_request
from tasks import TaskStore, render_task_card


class TestS3Acceptance(unittest.TestCase):
    def test_archive_endpoint_and_ui_card(self) -> None:
        store = TaskStore()
        t = store.add("Archive me", priority="low")
        code, body = handle_request(store, "POST", f"/tasks/{t.id}/archive")
        self.assertEqual(code, 200)
        self.assertTrue(t.archived)

        code_404, _ = handle_request(store, "POST", "/tasks/999/archive")
        self.assertEqual(code_404, 404)

        card = render_task_card(t)
        self.assertIn('data-archived="true"', card)
        self.assertIn("[archived]", card)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestS3Acceptance)
    res = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(0 if res.wasSuccessful() else 1)
