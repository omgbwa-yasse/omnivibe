"""F20 — individual development plans: objectives and actions; a training action creates a need."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext as _

from modules.hr.models import Employee
from omni.core.permissions import PermissionDenied

from .. import permissions as perms
from ..models import Course, DevelopmentAction, DevelopmentPlan, Skill
from .common import can_on, is_officer, is_self


def _may_edit(actor, employee: Employee) -> None:
    if not (is_officer(actor, employee.entity_id) or
            (not is_self(actor, employee) and can_on(actor, perms.ASSESS, employee))):
        raise PermissionDenied(perms.ASSESS)


def create_plan(*, actor, employee: Employee, title: str, starts_on: dt.date,
                ends_on: dt.date | None = None) -> DevelopmentPlan:
    _may_edit(actor, employee)
    if not title.strip():
        raise ValidationError({"title": _("A title is required.")})
    return DevelopmentPlan.objects.create(entity_id=employee.entity_id, employee=employee, title=title.strip(),
                                          starts_on=starts_on, ends_on=ends_on, created_by=actor)


@transaction.atomic
def add_action(*, actor, plan: DevelopmentPlan, kind: str, label: str, skill: Skill | None = None,
               target_level: int | None = None, course: Course | None = None,
               due_on: dt.date | None = None) -> DevelopmentAction:
    _may_edit(actor, plan.employee)
    if kind not in DevelopmentAction.Kind.values or not label.strip():
        raise ValidationError({"kind": _("Kind and label are required.")})
    need = None
    if kind == DevelopmentAction.Kind.TRAINING and (course or skill):
        from .needs import request_need
        need = request_need(actor=actor, employee=plan.employee, course=course, skill=None if course else skill,
                            target_level=target_level, reason=label)
    return DevelopmentAction.objects.create(entity_id=plan.entity_id, plan=plan, kind=kind, label=label.strip(),
                                            skill=skill, target_level=target_level, course=course, due_on=due_on,
                                            need=need, created_by=actor)


def set_action_status(*, actor, action: DevelopmentAction, status: str) -> DevelopmentAction:
    _may_edit(actor, action.plan.employee)
    if status not in DevelopmentAction.Status.values:
        raise ValidationError({"status": _("Unknown status.")})
    action.status = status
    action.save(update_fields=["status", "updated_at"])
    return action
