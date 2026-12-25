"""Reads of module 33: visible employees and objects, allowed actions."""
from __future__ import annotations

from django.db.models import QuerySet

from modules.hr import interface as hr
from modules.hr.models import Employee
from omni.core.activation import exclude_disabled

from . import permissions as perms
from .models import LeaveRequest
from .services.common import can, is_self


def visible_employees(user, permission: str = perms.VIEW) -> QuerySet[Employee]:
    """Rights scope (unit or entity, HR delegated scopes) plus one's own file."""
    return exclude_disabled(hr.employees_with(user, permission), "attendance")


def request_actions(user, req: LeaveRequest) -> list[str]:
    from .services.leave import can_approve
    S = LeaveRequest.Status
    own = is_self(user, req.employee)
    approver = (can_approve(user, req) or can(user, perms.APPROVE_HR, req.employee)) and not own
    hr_ok = can(user, perms.APPROVE_HR, req.employee) and not own
    out = []
    if req.status == S.DRAFT and (own or req.created_by_id == user.pk):
        out += ["update", "submit", "cancel"]
    if req.status == S.SUBMITTED and approver:
        out += ["approve", "reject"]
    if req.status == S.MANAGER_APPROVED and hr_ok:
        out += ["approve", "reject"]
    if req.status in (S.SUBMITTED, S.MANAGER_APPROVED) and (own or approver):
        out.append("cancel")
    if req.status in (S.APPROVED, S.CANCEL_REQUESTED) and (own or approver):
        out.append("cancel")
    if req.status == S.APPROVED and approver:
        out.append("shorten")
    if req.status not in (S.REJECTED, S.CANCELLED) and (own or can(user, perms.REQUEST_FOR_OTHERS, req.employee)):
        out.append("attach")
    return sorted(set(out))
