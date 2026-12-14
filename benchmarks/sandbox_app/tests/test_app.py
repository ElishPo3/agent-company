"""Baseline regression tests for sandbox_app."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from server import handle_request
from tasks import TaskStore, get_badge_color, render_task_card


class TestSandboxApp(unittest.TestCase):
    def test_add_and_list_tasks(self) -> None:
        store = TaskStore()
        t = store.add("Write docs", priority="low")
        self.assertEqual(t.id, 1)
        items = store.list_tasks()
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].title, "Write docs")

    def test_render_card_uses_badge_color(self) -> None:
        store = TaskStore()
        t = store.add("Fix header", priority="high")
        card = render_task_card(t)
        self.assertIn(get_badge_color("high"), card)
        self.assertIn("Fix header", card)

    def test_server_get_and_post(self) -> None:
        store = TaskStore()
        code, body = handle_request(store, "POST", "/tasks", {"title": "Ship v1.2", "priority": "medium"})
        self.assertEqual(code, 201)
        self.assertEqual(body["id"], 1)
        code2, body2 = handle_request(store, "GET", "/tasks")
        self.assertEqual(code2, 200)
        self.assertEqual(len(body2["items"]), 1)


if __name__ == "__main__":
    unittest.main()
