"""F13–F16, F19 — sessions, enrolments, attendance, closing with its effects (RG09, RG10, RG12–RG14, RG16)."""
from __future__ import annotations

import datetime as dt
import hashlib
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.hr.models import Employee
from omni.core import sequences
from omni.core.activation import is_enabled
from omni.core.errors import InvalidTransition
from omni.core.models import Entity
from omni.core.permissions import PermissionDenied

from .. import events
from .. import permissions as perms
from ..models import (
    Certificate,
    Course,
    Enrollment,
    Evaluation,
    EvaluationForm,
    PlanLine,
    Session,
    SessionCost,
    SessionSlot,
    SlotAttendance,
    Trainer,
    TrainingNeed,
)
from ..settings import as_bool, as_decimal, as_int, setting
from .common import can_on, is_officer, is_self, managers, notify, require

S = Session.Status
E = Enrollment.Status
WORKING = ("probation", "active", "suspended")


def generate_slots(session: Session) -> None:
    hours = as_decimal("session.slot_hours", session.entity_id) or Decimal("3.5")
    day = session.starts_on
    while day <= session.ends_on:
        if day.weekday() < 5 or session.starts_on == session.ends_on:
            for part in ("am", "pm"):
                SessionSlot.objects.get_or_create(session=session, date=day, part=part, defaults={"hours": hours})
        day += dt.timedelta(days=1)


@transaction.atomic
def create_session(*, actor, course: Course, starts_on: dt.date, ends_on: dt.date, place: str = "",
                   capacity_min: int = 0, capacity_max: int = 12, plan_line: PlanLine | None = None,
                   trainers: list[Trainer] | None = None, historical: bool = False) -> Session:
    entity_id = course.entity_id
    require(actor, perms.MANAGE, entity_id)
    if ends_on < starts_on:
        raise ValidationError({"ends_on": _("The end is before the start.")})
    if capacity_max < 1 or capacity_min > capacity_max:
        raise ValidationError({"capacity_max": _("Invalid capacity.")})
    if plan_line is not None and plan_line.plan.entity_id != entity_id:
        raise ValidationError({"plan_line": _("Unknown plan line.")})
    entity = Entity.objects.get(pk=entity_id)
    number = sequences.next_number(name="training.session", pattern=setting("numbering.session_pattern", entity_id),
                                   entity=entity, on=starts_on)
    s = Session.objects.create(entity_id=entity_id, number=number, course=course, plan_line=plan_line,
                               starts_on=starts_on, ends_on=ends_on, place=place, capacity_min=capacity_min,
                               capacity_max=capacity_max, historical=historical, created_by=actor)
    if trainers:
        s.trainers.set([t for t in trainers if t.entity_id == entity_id])
    generate_slots(s)
    return s


def _active(session: Session):
    return session.enrollments.filter(status__in=Enrollment.ACTIVE)


def _convocation(session: Session, enrollments, actor=None) -> None:
    for en in enrollments:
        notify("N02", entity_id=session.entity_id, recipients={en.employee.user_id} | managers(en.employee),
               actor=actor, link="/training", session_id=str(session.pk),
               title=_("Convocation: %(c)s on %(d)s, %(p)s") % {"c": session.course.name,
                                                                 "d": f"{session.starts_on:%d/%m/%Y}",
                                                                 "p": session.place or "—"})


@transaction.atomic
def session_action(*, actor, session: Session, action: str, reason: str = "") -> Session:
    require(actor, perms.MANAGE, session.entity_id)
    if action == "open" and session.status == S.DRAFT:
        session.status = S.OPEN
    elif action == "confirm" and session.status in (S.DRAFT, S.OPEN):
        session.status = S.CONFIRMED
        _convocation(session, session.enrollments.filter(status=E.REGISTERED).select_related("employee"), actor)
    elif action == "held" and session.status in (S.OPEN, S.CONFIRMED):
        session.status = S.HELD
    elif action == "cancel" and session.status in (S.DRAFT, S.OPEN, S.CONFIRMED):
        if not reason.strip():
            raise ValidationError({"reason": _("A reason is required.")})
        session.status, session.cancel_reason = S.CANCELLED, reason.strip()
        for en in _active(session).select_related("employee"):
            notify("N03", entity_id=session.entity_id, recipients={en.employee.user_id}, actor=actor,
                   title=_("Session cancelled: %(c)s (%(r)s)") % {"c": session.course.name, "r": reason})
            if en.need_id:
                TrainingNeed.objects.filter(pk=en.need_id).update(status=TrainingNeed.Status.APPROVED)
            en.status, en.withdrawn_reason, en.withdrawn_at = E.WITHDRAWN, reason, timezone.now()
            en.save(update_fields=["status", "withdrawn_reason", "withdrawn_at", "updated_at"])
    else:
        raise InvalidTransition(session.status, action)
    session.save(update_fields=["status", "cancel_reason", "updated_at"])
    return session


def _may_enroll(actor, session: Session, employee: Employee) -> None:
    if is_officer(actor, session.entity_id):
        return
    if not is_self(actor, employee) and can_on(actor, perms.ASSESS, employee):
        return
    if is_self(actor, employee) and as_bool("enrollment.self_service", session.entity_id) and \
            session.status == S.OPEN and session.course.visible:
        return
    raise PermissionDenied(perms.MANAGE)


def warnings_for(session: Session, employee: Employee) -> list[str]:
    out = []
    if session.course.prerequisites:
        out.append(_("Check the prerequisites: %(p)s") % {"p": session.course.prerequisites[:120]})
    if is_enabled("attendance", session.entity_id):
        from modules.attendance.interface import approved_absences
        for s, e in approved_absences([employee.pk], session.starts_on, session.ends_on).get(str(employee.pk), []):
            if s <= session.ends_on and e >= session.starts_on:
                out.append(_("Approved absence from %(s)s to %(e)s.") % {"s": f"{s:%d/%m}", "e": f"{e:%d/%m}"})
                break
    return out


@transaction.atomic
def enroll(*, actor, session: Session, employee: Employee, need: TrainingNeed | None = None,
           allow_closed: bool = False) -> tuple[Enrollment, list[str]]:
    _may_enroll(actor, session, employee)
    if employee.entity_id != session.entity_id or employee.status not in WORKING:
        raise ValidationError({"employee": _("Only a working employee of the entity can be enrolled.")})  # RG10
    if not allow_closed and session.status not in (S.DRAFT, S.OPEN, S.CONFIRMED):
        raise InvalidTransition(session.status, "enroll")                                        # RG12
    session = Session.objects.select_for_update().get(pk=session.pk)
    existing = Enrollment.objects.filter(session=session, employee=employee).first()
    if existing and existing.status != E.WITHDRAWN:
        raise ValidationError({"employee": _("Already enrolled.")})
    full = session.enrollments.filter(status=E.REGISTERED).count() >= session.capacity_max
    if full and not as_bool("enrollment.waitlist", session.entity_id):
        raise ValidationError({"employee": _("The session is full.")})                           # RG09
    status = E.WAITLISTED if full else E.REGISTERED
    if need is None:
        need = TrainingNeed.objects.filter(employee=employee, course=session.course,
                                           status__in=("approved", "planned", "manager_ok")).first()
    if existing:
        existing.status, existing.need, existing.withdrawn_reason, existing.withdrawn_at = status, need, "", None
        existing.enrolled_by = actor if getattr(actor, "pk", None) else None
        existing.save()
        en = existing
    else:
        en = Enrollment.objects.create(entity_id=session.entity_id, session=session, employee=employee,
                                       status=status, need=need, created_by=actor if getattr(actor, "pk", None)
                                       else None, enrolled_by=actor if getattr(actor, "pk", None) else None)
    if need is not None and need.status != TrainingNeed.Status.PLANNED:
        need.status = TrainingNeed.Status.PLANNED
        need.save(update_fields=["status", "updated_at"])
    if status == E.REGISTERED and session.status == S.CONFIRMED:
        _convocation(session, [en], actor)
    return en, warnings_for(session, employee)


@transaction.atomic
def withdraw(*, actor, enrollment: Enrollment, reason: str = "") -> Enrollment:
    session = enrollment.session
    if not (is_self(actor, enrollment.employee) or is_officer(actor, session.entity_id)
            or can_on(actor, perms.ASSESS, enrollment.employee)):
        raise PermissionDenied(perms.MANAGE)
    if enrollment.status not in Enrollment.ACTIVE or session.status in (S.HELD, S.CLOSED):
        raise InvalidTransition(enrollment.status, "withdraw")
    was_registered = enrollment.status == E.REGISTERED
    enrollment.status, enrollment.withdrawn_reason, enrollment.withdrawn_at = E.WITHDRAWN, reason, timezone.now()
    enrollment.save(update_fields=["status", "withdrawn_reason", "withdrawn_at", "updated_at"])
    if enrollment.need_id:
        TrainingNeed.objects.filter(pk=enrollment.need_id, status="planned").update(status="approved")
    if was_registered:                                                                           # RG09
        nxt = session.enrollments.filter(status=E.WAITLISTED).order_by("created_at").first()
        if nxt:
            nxt.status = E.REGISTERED
            nxt.save(update_fields=["status", "updated_at"])
            if session.status == S.CONFIRMED:
                _convocation(session, [nxt])
            else:
                notify("N02", entity_id=session.entity_id, recipients={nxt.employee.user_id},
                       title=_("A seat is free: you are enrolled in %(c)s") % {"c": session.course.name})
    return enrollment


def _may_attend(actor, session: Session) -> None:
    if is_officer(actor, session.entity_id):
        return
    from .common import can
    if can(actor, perms.ATTEND, session.entity_id) and \
            session.trainers.filter(employee__user_id=getattr(actor, "pk", None)).exists():
        return
    raise PermissionDenied(perms.ATTEND)


@transaction.atomic
def mark_attendance(*, actor, session: Session, rows: list[dict]) -> int:
    """F15 — rows `{enrollment_id, slot_id, status}`; refused once the session is closed (RG14)."""
    _may_attend(actor, session)
    session.refresh_from_db(fields=["status"])
    if session.status in (S.CLOSED, S.CANCELLED, S.DRAFT):
        raise InvalidTransition(session.status, "attendance")
    enrollments = {str(e.pk): e for e in session.enrollments.filter(status=E.REGISTERED)}
    slots = {str(s.pk): s for s in session.slots.all()}
    n = 0
    for r in rows:
        en, slot = enrollments.get(str(r.get("enrollment_id"))), slots.get(str(r.get("slot_id")))
        status = r.get("status")
        if en is None or slot is None or status not in SlotAttendance.Status.values:
            raise ValidationError({"rows": _("Unknown enrolment, slot or status.")})
        SlotAttendance.objects.update_or_create(enrollment=en, slot=slot, defaults={"status": status})
        n += 1
    return n


def set_score(*, actor, enrollment: Enrollment, score) -> Enrollment:
    _may_attend(actor, enrollment.session)
    if enrollment.session.status == S.CLOSED:
        raise InvalidTransition(enrollment.session.status, "score")
    enrollment.score = Decimal(str(score)) if score not in (None, "") else None
    enrollment.save(update_fields=["score", "updated_at"])
    return enrollment


def add_cost(*, actor, session: Session, nature: str, planned=0, actual=0, funder: str = "",
             funded=0) -> SessionCost:
    require(actor, perms.MANAGE, session.entity_id)
    if nature not in SessionCost.Nature.values:
        raise ValidationError({"nature": _("Unknown nature.")})
    return SessionCost.objects.create(entity_id=session.entity_id, session=session, nature=nature,
                                      planned=Decimal(str(planned or 0)), actual=Decimal(str(actual or 0)),
                                      funder=funder, funded=Decimal(str(funded or 0)), created_by=actor)


def fingerprint(c: Certificate) -> str:
    en = c.enrollment
    data = "|".join([c.number, str(en.employee_id), en.session.course.code, str(en.session.starts_on),
                     str(en.session.ends_on), str(en.hours), en.status])
    return hashlib.sha256(data.encode()).hexdigest()


def _certificate(en: Enrollment, on: dt.date, entity: Entity) -> Certificate:
    """RG16 — gapless number taken in the closing transaction."""
    number = sequences.next_number(name="training.certificate", entity=entity, on=on,
                                   pattern=setting("numbering.certificate_pattern", entity.pk))
    c = Certificate(entity_id=entity.pk, enrollment=en, number=number, issued_on=on)
    c.content_hash = fingerprint(c)
    c.save()
    return c


@transaction.atomic
def close_session(*, actor, session: Session, on: dt.date | None = None) -> dict:
    """F15 — results (RG13), qualifications, skill proposals, needs done, certificates, evaluations."""
    from .qualifications import grant
    from .skills import propose_from_training
    require(actor, perms.MANAGE, session.entity_id)
    session = Session.objects.select_for_update().get(pk=session.pk)
    if session.status not in (S.OPEN, S.CONFIRMED, S.HELD):
        raise InvalidTransition(session.status, "close")
    if on is None:
        on = session.ends_on if session.historical else max(session.ends_on, timezone.localdate())
    course, entity = session.course, Entity.objects.get(pk=session.entity_id)
    threshold = Decimal(course.attendance_threshold if course.attendance_threshold is not None
                        else as_int("session.attendance_threshold", entity.pk))
    slots = list(session.slots.all())
    total = len(slots) or 1
    forms = {f.kind: f for f in EvaluationForm.objects.filter(entity_id=entity.pk, is_active=True).order_by("order")}
    reaction = course.reaction_form or forms.get(EvaluationForm.Kind.REACTION)
    follow_days = as_int("evaluation.follow_up_days", entity.pk)
    counts = {"passed": 0, "failed": 0, "no_show": 0, "certificates": 0, "qualifications": 0}
    for en in session.enrollments.filter(status=E.REGISTERED).select_related("employee"):
        present = {a.slot_id for a in en.attendance.filter(status=SlotAttendance.Status.PRESENT)}
        if session.historical and not slots:
            present = set()
        rate = Decimal(100) if session.historical else (Decimal(len(present)) * 100 / total).quantize(Decimal("0.01"))
        en.attendance_rate = rate
        en.hours = course.hours if session.historical else sum((s.hours for s in slots if s.pk in present), Decimal(0))
        if not present and not session.historical:
            en.status = E.NO_SHOW
        elif rate >= threshold and (en.score is None or course.pass_mark is None or en.score >= course.pass_mark):
            en.status = E.PASSED
        else:
            en.status = E.FAILED
        en.save(update_fields=["attendance_rate", "hours", "status", "updated_at"])
        counts[en.status] += 1
        if en.status == E.NO_SHOW:
            continue
        if en.status == E.PASSED:
            if course.qualification_type_id:
                grant(actor=None, employee=en.employee, qtype=course.qualification_type, obtained_on=session.ends_on,
                      session=session)
                counts["qualifications"] += 1
            for target in course.skill_targets.select_related("skill"):
                propose_from_training(en, target.skill, target.level, session.ends_on)
            if en.need_id:
                TrainingNeed.objects.filter(pk=en.need_id).update(status=TrainingNeed.Status.DONE)
        if en.status == E.PASSED:
            _certificate(en, on, entity)
            counts["certificates"] += 1
        if not session.historical:
            if reaction:
                Evaluation.objects.create(entity_id=entity.pk, enrollment=en, form=reaction, kind=reaction.kind,
                                          due_on=on + dt.timedelta(days=as_int("evaluation.reminder_days", entity.pk)))
            follow = forms.get(EvaluationForm.Kind.FOLLOW_UP)
            if follow and follow_days and en.status == E.PASSED:
                Evaluation.objects.create(entity_id=entity.pk, enrollment=en, form=follow, kind=follow.kind,
                                          due_on=session.ends_on + dt.timedelta(days=follow_days))
    session.enrollments.filter(status=E.WAITLISTED).update(status=E.WITHDRAWN, withdrawn_reason="session closed")
    session.status, session.closed_at = S.CLOSED, timezone.now()
    session.closed_by = actor if getattr(actor, "pk", None) else None
    session.save(update_fields=["status", "closed_at", "closed_by", "updated_at"])
    events.emit(events.SESSION_CLOSED, entity_id=entity.pk, session_id=str(session.pk), course=course.code, **counts)
    return counts
