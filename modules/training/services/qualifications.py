"""F08–F10 — qualifications with expiry (RG07, RG08), recycling needs and alerts (N05, N06)."""
from __future__ import annotations

import calendar
import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.hr.models import Employee
from omni.core import audit

from .. import events
from .. import permissions as perms
from ..models import Qualification, QualificationType, TrainingNeed
from ..settings import as_int
from .common import managers, notify, officers, require


def add_months(day: dt.date, months: int) -> dt.date:
    m = day.month - 1 + months
    y, m = day.year + m // 12, m % 12 + 1
    return dt.date(y, m, min(day.day, calendar.monthrange(y, m)[1]))


def expiry(qtype: QualificationType, obtained_on: dt.date) -> dt.date | None:
    """RG07 — obtained + validity in months − 1 day; None = permanent."""
    if not qtype.validity_months:
        return None
    return add_months(obtained_on, qtype.validity_months) - dt.timedelta(days=1)


def grant(*, actor, employee: Employee, qtype: QualificationType, obtained_on: dt.date, session=None,
          proof: str = "") -> Qualification:
    """F08 — a qualification obtained by a session or proved by an external document."""
    if actor is not None:
        require(actor, perms.MANAGE, employee.entity_id)
    if qtype.entity_id != employee.entity_id:
        raise ValidationError({"qtype": _("Unknown qualification type.")})
    if session is None and not proof:
        raise ValidationError({"proof": _("An external qualification needs a proof.")})
    q = Qualification.objects.create(entity_id=employee.entity_id, employee=employee, qtype=qtype,
                                     obtained_on=obtained_on, expires_on=expiry(qtype, obtained_on),
                                     session=session, proof=proof, created_by=actor if actor else None)
    if q.expires_on and q.expires_on < timezone.localdate():
        q.status = Qualification.Status.EXPIRED
        q.save(update_fields=["status"])
    events.emit(events.QUALIFICATION_GRANTED, entity_id=employee.entity_id, employee_id=str(employee.pk),
                code=qtype.code, expires_on=q.expires_on.isoformat() if q.expires_on else None)
    return q


@transaction.atomic
def revoke(*, actor, qualification: Qualification, reason: str) -> Qualification:
    require(actor, perms.MANAGE, qualification.entity_id)
    if not reason.strip():
        raise ValidationError({"reason": _("A reason is required.")})
    if qualification.status == Qualification.Status.REVOKED:
        raise ValidationError({"status": _("Already revoked.")})
    qualification.status = Qualification.Status.REVOKED
    qualification.revoked_reason = reason.strip()
    qualification.revoked_at = timezone.now()
    qualification.save(update_fields=["status", "revoked_reason", "revoked_at", "updated_at"])
    audit.log(actor=actor, action="training.qualification_revoked", obj=qualification, data={"reason": reason})
    events.emit(events.QUALIFICATION_REVOKED, entity_id=qualification.entity_id,
                employee_id=str(qualification.employee_id), code=qualification.qtype.code)
    return qualification


def valid_on(employee_id, code: str, on: dt.date):
    """RG08 — valid at the date: obtained ≤ date ≤ expiry, not revoked."""
    from django.db.models import Q
    return Qualification.objects.filter(employee_id=employee_id, qtype__code=code, obtained_on__lte=on).exclude(
        status=Qualification.Status.REVOKED).filter(Q(expires_on__isnull=True) | Q(expires_on__gte=on))


def _recycling_need(q: Qualification) -> bool:
    """RG06 — one open need per employee × qualification type."""
    if TrainingNeed.objects.filter(employee_id=q.employee_id, qualification_type=q.qtype,
                                   status__in=TrainingNeed.OPEN).exists():
        return False
    TrainingNeed.objects.create(entity_id=q.entity_id, employee_id=q.employee_id, qualification_type=q.qtype,
                                course=q.qtype.recycling_course, origin=TrainingNeed.Origin.REGULATORY,
                                status=TrainingNeed.Status.APPROVED, priority=1,
                                reason=_("Recycling before %(d)s") % {"d": f"{q.expires_on:%d/%m/%Y}"})
    return True


def run(entity_id: int, on: dt.date) -> int:
    """F09 — notices at D-notice (need + N05) and expiries (event + N06); idempotent the same day."""
    sent = 0
    default_notice = as_int("qualifications.notice_days", entity_id)
    qs = Qualification.objects.filter(entity_id=entity_id, status=Qualification.Status.VALID,
                                      expires_on__isnull=False).select_related("qtype", "employee")
    for q in qs:
        e = q.employee
        recipients = {e.user_id} | managers(e) | officers(entity_id)
        if q.expires_on < on:
            with transaction.atomic():
                q.status = Qualification.Status.EXPIRED
                q.save(update_fields=["status", "updated_at"])
                events.emit(events.QUALIFICATION_EXPIRED, entity_id=entity_id, employee_id=str(e.pk),
                            code=q.qtype.code)
                notify("N06", entity_id=entity_id, recipients=recipients, link="/training/qualifications",
                       title=_("Qualification expired: %(q)s — %(n)s") % {"q": q.qtype.name, "n": e.full_name})
            sent += 1
            continue
        notice = q.qtype.notice_days or default_notice
        if q.notice_sent_on is None and q.expires_on - dt.timedelta(days=notice) <= on:
            with transaction.atomic():
                _recycling_need(q)
                q.notice_sent_on = on
                q.save(update_fields=["notice_sent_on", "updated_at"])
                notify("N05", entity_id=entity_id, recipients=recipients, link="/training/qualifications",
                       title=_("Qualification %(q)s of %(n)s expires on %(d)s")
                       % {"q": q.qtype.name, "n": e.full_name, "d": f"{q.expires_on:%d/%m/%Y}"})
            sent += 1
    return sent
