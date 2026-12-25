"""F11–F12 — training needs and requests (circuit D5, RG06) and the annual plan (RG11)."""
from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.hr.models import Employee
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied

from .. import events
from .. import permissions as perms
from ..models import Course, PlanLine, Skill, TrainingNeed, TrainingPlan
from ..settings import as_bool
from .common import can_on, is_officer, is_self, managers, notify, officers, require, require_any

N = TrainingNeed
S = N.Status


def _duplicate(employee: Employee, course: Course | None, skill: Skill | None) -> bool:
    qs = N.objects.filter(employee=employee, status__in=N.OPEN)
    if course is not None:
        return qs.filter(course=course).exists()
    return qs.filter(skill=skill).exists()


@transaction.atomic
def request_need(*, actor, employee: Employee, course: Course | None = None, skill: Skill | None = None,
                 target_level: int | None = None, reason: str = "", origin: str | None = None,
                 priority: int = 2) -> TrainingNeed:
    """Employee request → manager (P05) → officer; a manager's need skips its own step; an officer's is approved."""
    entity_id = employee.entity_id
    if course is None and skill is None:
        raise ValidationError({"course": _("Choose a course or a skill.")})
    for obj in (course, skill):
        if obj is not None and obj.entity_id != entity_id:
            raise ValidationError({"course": _("Unknown course or skill.")})
    if _duplicate(employee, course, skill):
        raise ValidationError({"course": _("An open need already exists for this employee.")})       # RG06
    if is_officer(actor, entity_id):
        status, origin = S.APPROVED, origin or N.Origin.MANAGER
    elif can_on(actor, perms.ASSESS, employee) and not is_self(actor, employee):
        status, origin = S.MANAGER_APPROVED, N.Origin.MANAGER
    elif is_self(actor, employee):
        require_any(actor, perms.REQUEST, entity_id)
        status = S.REQUESTED if as_bool("requests.manager_approval", entity_id) else S.MANAGER_APPROVED
        origin = N.Origin.EMPLOYEE
    else:
        raise PermissionDenied(perms.REQUEST)
    need = N.objects.create(entity_id=entity_id, employee=employee, course=course, skill=skill,
                            target_level=target_level, reason=reason, origin=origin, status=status,
                            priority=priority, created_by=actor,
                            decided_by=actor if status == S.APPROVED else None,
                            decided_at=timezone.now() if status == S.APPROVED else None)
    title = _("Training request of %(n)s: %(c)s") % {"n": employee.full_name, "c": course or skill}
    if status == S.REQUESTED:
        notify("N01", entity_id=entity_id, recipients=managers(employee), actor=actor, title=title,
               link="/training/plan")
    elif status == S.MANAGER_APPROVED:
        notify("N01", entity_id=entity_id, recipients=officers(entity_id), actor=actor, title=title,
               link="/training/plan")
    return need


@transaction.atomic
def decide_need(*, actor, need: TrainingNeed, approve: bool, note: str = "") -> TrainingNeed:
    e = need.employee
    if not approve and not note.strip():
        raise ValidationError({"note": _("A reason is required to reject.")})
    if need.status == S.REQUESTED:
        if is_self(actor, e) or not (is_officer(actor, e.entity_id) or can_on(actor, perms.ASSESS, e)):
            raise PermissionDenied(perms.ASSESS)
        need.manager_decided_by = actor
        if approve:
            need.status = S.APPROVED if is_officer(actor, e.entity_id) else S.MANAGER_APPROVED
    elif need.status == S.MANAGER_APPROVED:
        require(actor, perms.MANAGE, e.entity_id)
        if approve:
            need.status = S.APPROVED
    else:
        raise InvalidTransition(need.status, "decide")
    if not approve:
        need.status = S.REJECTED
    need.decision_note = note.strip()
    if need.status in (S.APPROVED, S.REJECTED):
        need.decided_by, need.decided_at = actor, timezone.now()
    need.save()
    events.emit(events.NEED_DECIDED, entity_id=e.entity_id, need_id=str(need.pk), status=need.status)
    to = {e.user_id, need.created_by_id}
    if need.status == S.MANAGER_APPROVED:
        notify("N01", entity_id=e.entity_id, recipients=officers(e.entity_id), actor=actor, link="/training/plan",
               title=_("Training request of %(n)s approved by the manager") % {"n": e.full_name})
    else:
        notify("N01", entity_id=e.entity_id, recipients=to, actor=actor, link="/training",
               title=(_("Training request approved") if approve else _("Training request rejected: %(r)s")
                      % {"r": note}))
    return need


# ── F12 plan ────────────────────────────────────────────────────────────────────────────────
def create_plan(*, actor, entity_id: int, year: int, budget=0) -> TrainingPlan:
    require(actor, perms.MANAGE, entity_id)
    if TrainingPlan.objects.filter(entity_id=entity_id, year=year).exists():
        raise ValidationError({"year": _("A plan already exists for this year.")})               # RG11
    return TrainingPlan.objects.create(entity_id=entity_id, year=year, budget=budget, created_by=actor)


def _editable(plan: TrainingPlan) -> None:
    if plan.status == TrainingPlan.Status.CLOSED:
        raise InvalidTransition(plan.status, "edit")                                             # RG11


@transaction.atomic
def add_line(*, actor, plan: TrainingPlan, course: Course, seats: int = 1, budget=0, note: str = "",
             needs: list[TrainingNeed] | None = None) -> PlanLine:
    require(actor, perms.MANAGE, plan.entity_id)
    _editable(plan)
    if course.entity_id != plan.entity_id:
        raise ValidationError({"course": _("Unknown course.")})
    line = PlanLine.objects.create(entity_id=plan.entity_id, plan=plan, course=course, seats=seats, budget=budget,
                                   note=note, created_by=actor)
    for need in needs or []:
        if need.entity_id == plan.entity_id and need.status == S.APPROVED:
            need.plan_line, need.course = line, need.course or course
            need.status = S.PLANNED
            need.save(update_fields=["plan_line", "course", "status", "updated_at"])
    return line


def update_plan(*, actor, plan: TrainingPlan, budget=None) -> TrainingPlan:
    require(actor, perms.MANAGE, plan.entity_id)
    _editable(plan)
    if budget is not None:
        plan.budget = budget
        plan.save(update_fields=["budget", "updated_at"])
    return plan


@transaction.atomic
def plan_action(*, actor, plan: TrainingPlan, action: str) -> TrainingPlan:
    require(actor, perms.MANAGE, plan.entity_id)
    P = TrainingPlan.Status
    if action == "approve" and plan.status == P.DRAFT:
        plan.status, plan.approved_at = P.APPROVED, timezone.now()
    elif action == "close" and plan.status == P.APPROVED:
        plan.status, plan.closed_at = P.CLOSED, timezone.now()
    else:
        raise InvalidTransition(plan.status, action)
    plan.save(update_fields=["status", "approved_at", "closed_at", "updated_at"])
    return plan


@transaction.atomic
def copy_plan(*, actor, plan: TrainingPlan) -> TrainingPlan:
    """F12 — copy the lines not carried out to year N+1."""
    nxt = TrainingPlan.objects.filter(entity_id=plan.entity_id, year=plan.year + 1).first() or \
        create_plan(actor=actor, entity_id=plan.entity_id, year=plan.year + 1, budget=plan.budget)
    _editable(nxt)
    for line in plan.lines.all():
        done = sum(s.enrollments.filter(status="passed").count() for s in line.sessions.filter(status="closed"))
        if done < line.seats:
            PlanLine.objects.create(entity_id=plan.entity_id, plan=nxt, course=line.course, seats=line.seats - done,
                                    budget=line.budget, note=line.note, created_by=actor)
    return nxt
