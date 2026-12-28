"""AI tools of module 12 (registry: omni/ai_tools.py)."""
from __future__ import annotations

import datetime as dt

from omni.ai_tools import Tool, register

from modules.tasks.selectors import visible_tasks
from modules.tasks.services.task import create_task


def my_tasks(*, user, entity_id: int, status: str = "open") -> dict:
    qs = visible_tasks(user).filter(entity_id=entity_id).filter(assignee_id=user.pk)
    qs = qs.filter(status__in=["todo", "in_progress"]) if status == "open" else qs
    return {"tasks": [{"id": str(t.pk), "title": t.title, "status": t.status, "priority": t.priority,
                       "due_on": t.due_on.isoformat() if t.due_on else None} for t in qs.order_by("due_on")[:20]]}


def create_task_tool(*, user, entity_id: int, title: str, due_on: str | None = None, priority: str = "normal",
                     description: str = "") -> dict:
    task = create_task(actor=user, entity_id=entity_id, title=title, description=description, priority=priority,
                       due_on=dt.date.fromisoformat(due_on) if due_on else None, assignee_id=user.pk)
    return {"id": str(task.pk), "title": task.title, "link": f"/tasks/{task.pk}"}


def register_tools() -> None:
    register(Tool(name="my_tasks", module="tasks", access="read",
                  description="List the open tasks assigned to the current user.",
                  parameters={"type": "object", "properties": {"status": {"type": "string", "enum": ["open", "all"]}}},
                  handler=my_tasks))
    register(Tool(name="create_task", module="tasks", access="write",
                  description="Create a task assigned to the current user.",
                  parameters={"type": "object", "properties": {
                      "title": {"type": "string"}, "description": {"type": "string"},
                      "due_on": {"type": "string", "description": "YYYY-MM-DD"},
                      "priority": {"type": "string", "enum": ["low", "normal", "high"]}}, "required": ["title"]},
                  handler=create_task_tool))
