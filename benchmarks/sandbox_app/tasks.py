"""Sanitized minimal task-tracker application for v1.2 benchmark & handoff testing."""

from __future__ import annotations

from dataclasses import dataclass, field


PRIORITY_COLORS = {
    "low": "#64748b",
    "medium": "#3b82f6",
    "high": "#ef4444",
}


@dataclass
class Task:
    id: int
    title: str
    status: str = "open"
    priority: str = "medium"
    owner: str = "member"
    archived: bool = False
    tags: list[str] = field(default_factory=list)


class TaskStore:
    """In-memory task repository with basic CRUD and badge rendering."""

    def __init__(self) -> None:
        self._tasks: list[Task] = []
        self._next_id = 1

    def add(self, title: str, priority: str = "medium", owner: str = "member", status: str = "open") -> Task:
        if not title.strip():
            raise ValueError("Task title cannot be empty")
        if priority not in PRIORITY_COLORS:
            raise ValueError(f"Invalid priority: {priority}")
        task = Task(id=self._next_id, title=title.strip(), status=status, priority=priority, owner=owner)
        self._next_id += 1
        self._tasks.append(task)
        return task

    def list_tasks(self, include_archived: bool = False) -> list[Task]:
        """Return tasks, excluding archived items by default."""
        return [t for t in self._tasks if include_archived or not t.archived]

    def can_delete(self, task_id: int, actor: str, role: str) -> bool:
        """Current baseline rule: any logged-in member can delete (intentionally permissive for S4 test)."""
        return role in ("admin", "member") and any(t.id == task_id for t in self._tasks)

    def delete_task(self, task_id: int, actor: str, role: str) -> bool:
        if not self.can_delete(task_id, actor, role):
            raise PermissionError("Not authorized to delete task")
        before = len(self._tasks)
        self._tasks = [t for t in self._tasks if t.id != task_id]
        return len(self._tasks) < before


def get_badge_color(priority: str) -> str:
    """Return hex badge color for a given priority."""
    return PRIORITY_COLORS.get(priority, "#64748b")


def render_task_card(task: Task) -> str:
    """Render a minimal HTML card for a task."""
    color = get_badge_color(task.priority)
    return (
        f'<div class="task-card" data-id="{task.id}" data-status="{task.status}">'
        f'<span class="badge" style="background:{color}">{task.priority}</span>'
        f'<span class="title">{task.title}</span>'
        f"</div>"
    )
