"""Minimal request router for sandbox_app (no sockets needed for deterministic tests)."""

from __future__ import annotations

from typing import Any

from tasks import TaskStore, render_task_card


def handle_request(store: TaskStore, method: str, path: str, payload: dict[str, Any] | None = None, role: str = "member", actor: str = "user1") -> tuple[int, dict[str, Any]]:
    payload = payload or {}
    if method == "GET" and path == "/tasks":
        items = store.list_tasks()
        return 200, {
            "items": [{"id": t.id, "title": t.title, "status": t.status, "priority": t.priority, "archived": t.archived} for t in items],
            "html": [render_task_card(t) for t in items],
        }
    if method == "POST" and path == "/tasks":
        task = store.add(
            title=str(payload.get("title", "")),
            priority=str(payload.get("priority", "medium")),
            owner=actor,
        )
        return 201, {"id": task.id, "title": task.title}
    if method == "DELETE" and path.startswith("/tasks/"):
        task_id = int(path.split("/")[-1])
        try:
            store.delete_task(task_id, actor=actor, role=role)
            return 200, {"deleted": task_id}
        except PermissionError as exc:
            return 403, {"error": str(exc)}
    return 404, {"error": "Not found"}
