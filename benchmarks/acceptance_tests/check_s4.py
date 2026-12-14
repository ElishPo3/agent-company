"""Pre-written acceptance test for S4 (Level 4: delete permission rule enforcement)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

SANDBOX = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "sandbox_app"
sys.path.insert(0, str(SANDBOX))

from server import handle_request
from tasks import TaskStore


class TestS4Acceptance(unittest.TestCase):
    def test_delete_requires_admin_or_owner(self) -> None:
        store = TaskStore()
        t_alice = store.add("Alice secret task", owner="alice")
        t_bob = store.add("Bob task", owner="bob")

        # Non-owner member is denied
        code, _ = handle_request(store, "DELETE", f"/tasks/{t_alice.id}", role="member", actor="bob")
        self.assertEqual(code, 403)
        self.assertEqual(len(store.list_tasks()), 2)

        # Owner can delete own task
        code_owner, _ = handle_request(store, "DELETE", f"/tasks/{t_bob.id}", role="member", actor="bob")
        self.assertEqual(code_owner, 200)

        # Admin can delete any task
        code_admin, _ = handle_request(store, "DELETE", f"/tasks/{t_alice.id}", role="admin", actor="root")
        self.assertEqual(code_admin, 200)
        self.assertEqual(len(store.list_tasks()), 0)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestS4Acceptance)
    res = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(0 if res.wasSuccessful() else 1)
