"""AI tools of module 31 (registry: omni/ai_tools.py). Read only; never sensitive fields."""
from __future__ import annotations

from django.utils import timezone

from omni.ai_tools import Tool, register

from modules.hr import permissions as perms
from modules.hr.selectors import can, visible_employees
from modules.hr.services import reports


def hr_headcount(*, user, entity_id: int) -> dict:
    if not can(user, perms.REPORT, entity_id=entity_id, unit_id=None):
        return {"error": "permission"}
    return reports.headcount(visible_employees(user).filter(entity_id=entity_id), entity_id, timezone.localdate())


def hr_find_employee(*, user, entity_id: int, query: str) -> dict:
    qs = visible_employees(user).filter(entity_id=entity_id, anonymized_at__isnull=True,
                                        last_name__icontains=query)[:10]
    return {"employees": [{"id": str(e.pk), "name": e.full_name, "number": e.number, "status": e.status,
                           "job": e.job.name if e.job else None, "unit": e.unit.name if e.unit else None,
                           "link": f"/hr/employees/{e.pk}"} for e in qs]}


def register_tools() -> None:
    register(Tool(name="hr_headcount", module="hr", access="read",
                  description="Headcount and full-time equivalents of the entity today.",
                  parameters={"type": "object", "properties": {}}, handler=hr_headcount))
    register(Tool(name="hr_find_employee", module="hr", access="read",
                  description="Find employees by last name (number, job, unit; no personal data).",
                  parameters={"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
                  handler=hr_find_employee))
