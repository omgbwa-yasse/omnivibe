"""SD08 — absence requests: request (F09), two-level approval (F10), cancellation (F11), supporting documents
(F12), delegation (F13), collective absences (F18). Rules RG20–RG24, SoD2."""
from __future__ import annotations

import datetime as dt
import uuid
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.hr import interface as hr
from modules.hr.models import Employee
from omni.core import audit
from omni.core.errors import InvalidTransition
from omni.core.sequences import next_number

from .. import events
from .. import permissions as perms
from ..models import AbsenceType, ApprovalDelegation, BalanceMovement, LeaveRequest
from ..settings import as_bool, as_decimal, as_int, setting
from .balance import available, balance_for, move
from .common import actor_or_none, can, ensure_open, is_self, not_self, notify, require
from .schedule import planned

S = LeaveRequest.Status
ALLOWED_EXT = {"pdf", "jpg", "jpeg", "png"}


# ── Duration ────────────────────────────────────────────────────────────────────────────────
def days_due(employee: Employee, absence_type: AbsenceType, starts_on: dt.date, ends_on: dt.date, *,
             start_afternoon: bool = False, end_morning: bool = False, hours: Decimal | None = None) -> Decimal:
    """RG23 — days due between two dates: working days of the employee's schedule, holidays excluded (or calendar
    days for the types so configured); hourly types count hours."""
    if absence_type.unit == AbsenceType.Unit.HOUR:
        return Decimal(hours or 0)
    total = Decimal("0")
    day = starts_on
    while day <= ends_on:
        if absence_type.calendar_days:
            share = Decimal("1")
        else:
            p = planned(employee, day)
            share = Decimal("0") if not p["minutes"] else (Decimal("0.5") if p["holiday"] else Decimal("1"))
        if share and ((day == starts_on and start_afternoon) or (day == ends_on and end_morning)):
            share = share / 2
        total += share
        day += dt.timedelta(days=1)
    return total


# ── Approvers ───────────────────────────────────────────────────────────────────────────────
def _delegates(user_ids: set[int], on: dt.date) -> set[int]:
    rows = ApprovalDelegation.objects.filter(delegator_id__in=user_ids, starts_on__lte=on, ends_on__gte=on)
    return set(rows.values_list("delegate_id", flat=True))


def manager_ids(employee: Employee) -> set[int]:
    """Line managers of the employee (holders of attendance.approve on the unit) and their delegates (F13)."""
    ids = {u for u in hr.hr_officers(employee, perms.APPROVE)} | hr.line_managers(employee)
    ids.discard(employee.user_id)
    ids |= _delegates(ids, timezone.localdate())
    return ids


def hr_ids(employee: Employee) -> set[int]:
    ids = hr.hr_officers(employee, perms.APPROVE_HR)
    ids.discard(employee.user_id)
    return ids


def needs_hr(req: LeaveRequest) -> bool:
    return req.absence_type.requires_hr_approval or as_bool("leave.hr_second_level", req.entity_id)


def _is_delegate_for(actor, employee: Employee) -> bool:
    managers = hr.line_managers(employee) | hr.hr_officers(employee, perms.APPROVE)
    return getattr(actor, "pk", None) in _delegates(managers, timezone.localdate())


def can_approve(actor, req: LeaveRequest) -> bool:
    return can(actor, perms.APPROVE, req.employee) or _is_delegate_for(actor, req.employee)


# ── Request ─────────────────────────────────────────────────────────────────────────────────
def _check(req: LeaveRequest, *, exclude_id=None) -> list[str]:
    """RG20–RG24 and the type limits. Returns warnings; raises on refusals."""
    t, e = req.absence_type, req.employee
    warnings: list[str] = []
    if t.entity_id != e.entity_id or not t.is_active:
        raise ValidationError({"absence_type": [_("Choose an active absence type of this entity.")]})
    if req.ends_on < req.starts_on:
        raise ValidationError({"ends_on": [_("The end is before the start.")]})
    if t.unit == AbsenceType.Unit.HOUR:
        if req.starts_on != req.ends_on or not req.hours or req.hours <= 0:
            raise ValidationError({"hours": [_("An hourly absence is one day with a number of hours.")]})
    if t.unit == AbsenceType.Unit.DAY and (req.start_afternoon or req.end_morning):
        raise ValidationError({"start_afternoon": [_("This type is taken in whole days.")]})
    if t.sex and e.sex != t.sex:
        raise ValidationError({"absence_type": [_("This type is not available for this employee.")]})
    if not hr.situation(e.pk, req.starts_on).get("in_force"):
        raise ValidationError({"starts_on": [_("No contract in force on this date.")]})
    ensure_open(e, req.starts_on)
    overlap = LeaveRequest.objects.filter(employee=e, starts_on__lte=req.ends_on, ends_on__gte=req.starts_on,
                                          status__in=[S.SUBMITTED, S.MANAGER_APPROVED, S.APPROVED,
                                                      S.CANCEL_REQUESTED]).exclude(pk=exclude_id)
    for other in overlap:
        same_day_halves = (other.ends_on == req.starts_on and other.end_morning and req.start_afternoon) or \
            (other.starts_on == req.ends_on and other.start_afternoon and req.end_morning)
        if not same_day_halves:
            raise ValidationError({"starts_on": [_("Another absence covers these dates (%(n)s).")
                                                 % {"n": other.number or other.starts_on}]})
    req.days = days_due(e, t, req.starts_on, req.ends_on, start_afternoon=req.start_afternoon,
                        end_morning=req.end_morning, hours=req.hours)
    if req.days <= 0:
        raise ValidationError({"ends_on": [_("No working day in this period.")]})
    if t.max_per_request and req.days > t.max_per_request:
        raise ValidationError({"ends_on": [_("At most %(n)s days per request for this type.")
                                           % {"n": t.max_per_request}]})
    if t.annual_cap:
        year = req.starts_on.year
        used = LeaveRequest.objects.filter(employee=e, absence_type=t, starts_on__year=year,
                                           status__in=[S.SUBMITTED, S.MANAGER_APPROVED, S.APPROVED]).exclude(
            pk=exclude_id).aggregate(s=Sum("days"))["s"] or 0
        if Decimal(used) + req.days > t.annual_cap:
            raise ValidationError({"ends_on": [_("Yearly maximum of %(n)s days reached for this type.")
                                               % {"n": t.annual_cap}]})
    if t.notice_days:
        notice = (req.starts_on - timezone.localdate()).days
        if notice < t.notice_days:
            msg = _("Notice of %(n)s days not respected.") % {"n": t.notice_days}
            if as_bool("leave.notice_blocking", e.entity_id):
                raise ValidationError({"starts_on": [msg]})
            warnings.append(msg)
    if t.deducts_balance:
        free = available(e, t, req.starts_on)
        if exclude_id:
            free += req.days if req.status in (S.SUBMITTED, S.MANAGER_APPROVED) else 0
        if free - req.days < -as_decimal("balance.negative_max_days", e.entity_id):
            raise ValidationError({"__all__": [_("Insufficient balance: %(free)s available.") % {"free": free}]})
    return warnings


@transaction.atomic
def create_request(*, actor, employee: Employee, data: dict, submit: bool = True) -> tuple[LeaveRequest, list[str]]:
    """F09 — for oneself, or for an employee with attendance.request_for_others."""
    require(actor, perms.REQUEST_FOR_OTHERS, employee, allow_self=True)
    req = LeaveRequest(entity_id=employee.entity_id, employee=employee, created_by=actor_or_none(actor),
                       absence_type=data["absence_type"], starts_on=data["starts_on"], ends_on=data["ends_on"],
                       start_afternoon=bool(data.get("start_afternoon")), end_morning=bool(data.get("end_morning")),
                       hours=data.get("hours"), reason=data.get("reason", ""))
    warnings = _check(req)
    req.save()
    audit.log(actor=actor, action="attendance.leave_created", obj=req, data={"days": str(req.days)})
    if submit:
        submit_request(actor=actor, req=req)
    return req, warnings


@transaction.atomic
def update_request(*, actor, req: LeaveRequest, data: dict) -> tuple[LeaveRequest, list[str]]:
    if req.status != S.DRAFT:
        raise InvalidTransition(req.status, "update")
    require(actor, perms.REQUEST_FOR_OTHERS, req.employee, allow_self=True)
    for k in ("absence_type", "starts_on", "ends_on", "start_afternoon", "end_morning", "hours", "reason"):
        if k in data:
            setattr(req, k, data[k])
    warnings = _check(req, exclude_id=req.pk)
    req.save()
    return req, warnings


@transaction.atomic
def submit_request(*, actor, req: LeaveRequest) -> LeaveRequest:
    if req.status != S.DRAFT:
        raise InvalidTransition(req.status, "submit")
    require(actor, perms.REQUEST_FOR_OTHERS, req.employee, allow_self=True)
    _check(req, exclude_id=req.pk)
    if not req.number:
        req.number = next_number(name="attendance_leave_request",
                                 pattern=str(setting("numbering.request_pattern", req.entity_id)),
                                 entity=req.employee.entity, on=timezone.localdate(), reset="yearly")
    req.status, req.submitted_at = S.SUBMITTED, timezone.now()
    req.save(update_fields=["number", "status", "submitted_at", "days", "updated_at"])
    events.emit(events.LEAVE_REQUESTED, request_id=str(req.pk), employee_id=str(req.employee_id),
                entity_id=req.entity_id, type=req.absence_type.code, starts_on=str(req.starts_on),
                ends_on=str(req.ends_on), days=str(req.days))
    approvers = manager_ids(req.employee) or hr_ids(req.employee)
    notify("N01", req.employee, title=_("Absence request %(n)s of %(e)s to approve")
           % {"n": req.number, "e": req.employee.full_name}, recipients=approvers, actor=actor,
           link=f"/attendance/requests/{req.pk}")
    return req


@transaction.atomic
def approve(*, actor, req: LeaveRequest, note: str = "") -> LeaveRequest:
    """F10 — level 1 (manager), then HR when the type or P19 requires it. HR may decide both levels at once."""
    not_self(actor, req.employee, "SoD2")
    now = timezone.now()
    hr_ok = can(actor, perms.APPROVE_HR, req.employee)
    if req.status == S.SUBMITTED:
        if not (can_approve(actor, req) or hr_ok):
            from omni.core.permissions import PermissionDenied
            raise PermissionDenied(perms.APPROVE)
        req.manager_by, req.manager_at = actor, now
        if needs_hr(req) and not hr_ok:
            req.status = S.MANAGER_APPROVED
            req.decision_note = note
            req.save(update_fields=["status", "manager_by", "manager_at", "decision_note", "updated_at"])
            notify("N01", req.employee, title=_("Absence request %(n)s to approve (HR)") % {"n": req.number},
                   recipients=hr_ids(req.employee), actor=actor, link=f"/attendance/requests/{req.pk}")
            return req
    elif req.status == S.MANAGER_APPROVED:
        require(actor, perms.APPROVE_HR, req.employee)
    else:
        raise InvalidTransition(req.status, "approve")
    if needs_hr(req) or req.status == S.MANAGER_APPROVED:
        req.hr_by, req.hr_at = actor, now
    _check(req, exclude_id=req.pk)
    req.status, req.decision_note = S.APPROVED, note
    req.save()
    if req.absence_type.deducts_balance:
        move(balance_for(req.employee, req.absence_type, req.starts_on), BalanceMovement.Kind.TAKEN, -req.days,
             req.starts_on, reason=req.number, request=req, actor=actor, key=f"take-{req.pk}")
    _after_change(req)
    events.emit(events.LEAVE_APPROVED, request_id=str(req.pk), employee_id=str(req.employee_id),
                entity_id=req.entity_id, user_id=req.employee.user_id, type=req.absence_type.code,
                type_name=req.absence_type.name if not req.absence_type.confidential else _("Absence"),
                starts_on=str(req.starts_on), ends_on=str(req.ends_on), days=str(req.days))
    notify("N02", req.employee, title=_("Your absence %(n)s is approved") % {"n": req.number},
           recipients={req.employee.user_id} if req.employee.user_id else set(), actor=actor,
           link=f"/attendance/requests/{req.pk}")
    if as_bool("leave.notify_team", req.entity_id) and req.employee.unit_id:
        team = set(Employee.objects.filter(unit_id=req.employee.unit_id, user__isnull=False).exclude(
            pk=req.employee_id).values_list("user_id", flat=True))
        notify("N04", req.employee, title=_("%(e)s absent from %(a)s to %(b)s")
               % {"e": req.employee.full_name, "a": req.starts_on, "b": req.ends_on}, recipients=team, actor=actor)
    return req


@transaction.atomic
def reject(*, actor, req: LeaveRequest, note: str) -> LeaveRequest:
    not_self(actor, req.employee, "SoD2")
    if req.status == S.SUBMITTED:
        if not (can_approve(actor, req) or can(actor, perms.APPROVE_HR, req.employee)):
            from omni.core.permissions import PermissionDenied
            raise PermissionDenied(perms.APPROVE)
    elif req.status == S.MANAGER_APPROVED:
        require(actor, perms.APPROVE_HR, req.employee)
    else:
        raise InvalidTransition(req.status, "reject")
    if not note.strip():
        raise ValidationError({"note": [_("Give the reason of the refusal.")]})
    req.status, req.decision_note = S.REJECTED, note
    req.save(update_fields=["status", "decision_note", "updated_at"])
    events.emit(events.LEAVE_REJECTED, request_id=str(req.pk), employee_id=str(req.employee_id),
                entity_id=req.entity_id)
    notify("N02", req.employee, title=_("Your absence %(n)s is refused") % {"n": req.number},
           recipients={req.employee.user_id} if req.employee.user_id else set(), actor=actor,
           link=f"/attendance/requests/{req.pk}")
    return req


@transaction.atomic
def cancel(*, actor, req: LeaveRequest, reason: str = "") -> LeaveRequest:
    """F11 — free before approval; an approved future absence is cancelled by an approver, or on request."""
    own = is_self(actor, req.employee) or req.created_by_id == getattr(actor, "pk", None)
    approver = can_approve(actor, req) or can(actor, perms.APPROVE_HR, req.employee)
    if req.status in (S.DRAFT, S.SUBMITTED, S.MANAGER_APPROVED):
        if not (own or approver):
            require(actor, perms.REQUEST_FOR_OTHERS, req.employee)
        return _cancelled(actor, req, reason)
    if req.status not in (S.APPROVED, S.CANCEL_REQUESTED):
        raise InvalidTransition(req.status, "cancel")
    if req.starts_on <= timezone.localdate():
        raise ValidationError({"__all__": [_("This absence has started: shorten it instead.")]})
    if approver and not is_self(actor, req.employee):
        return _cancelled(actor, req, reason)
    if own and req.status == S.APPROVED:
        req.status, req.decision_note = S.CANCEL_REQUESTED, reason
        req.save(update_fields=["status", "decision_note", "updated_at"])
        notify("N07", req.employee, title=_("Cancellation of %(n)s requested") % {"n": req.number},
               recipients=manager_ids(req.employee) or hr_ids(req.employee), actor=actor,
               link=f"/attendance/requests/{req.pk}")
        return req
    raise InvalidTransition(req.status, "cancel")


def _cancelled(actor, req: LeaveRequest, reason: str) -> LeaveRequest:
    was_approved = req.status in (S.APPROVED, S.CANCEL_REQUESTED)
    ensure_open(req.employee, req.starts_on)
    req.status, req.decision_note = S.CANCELLED, reason or req.decision_note
    req.save(update_fields=["status", "decision_note", "updated_at"])
    if was_approved and req.absence_type.deducts_balance:
        move(balance_for(req.employee, req.absence_type, req.starts_on), BalanceMovement.Kind.RETURNED, req.days,
             timezone.localdate(), reason=req.number, request=req, actor=actor, key=f"return-{req.pk}")
    if was_approved:
        _after_change(req)
    events.emit(events.LEAVE_CANCELLED, request_id=str(req.pk), employee_id=str(req.employee_id),
                entity_id=req.entity_id, user_id=req.employee.user_id)
    return req


@transaction.atomic
def shorten(*, actor, req: LeaveRequest, new_end: dt.date, reason: str) -> LeaveRequest:
    """F11 — early return: the end moves back, the difference returns to the balance."""
    if req.status != S.APPROVED:
        raise InvalidTransition(req.status, "shorten")
    if not (can_approve(actor, req) or can(actor, perms.APPROVE_HR, req.employee)):
        from omni.core.permissions import PermissionDenied
        raise PermissionDenied(perms.APPROVE)
    if not (req.starts_on <= new_end < req.ends_on):
        raise ValidationError({"ends_on": [_("The new end must fall within the absence.")]})
    ensure_open(req.employee, new_end + dt.timedelta(days=1))
    old_days, old_end = req.days, req.ends_on
    req.ends_on, req.end_morning = new_end, False
    req.days = days_due(req.employee, req.absence_type, req.starts_on, new_end, start_afternoon=req.start_afternoon,
                        hours=req.hours)
    req.decision_note = reason
    req.save(update_fields=["ends_on", "end_morning", "days", "decision_note", "updated_at"])
    if req.absence_type.deducts_balance and old_days > req.days:
        move(balance_for(req.employee, req.absence_type, req.starts_on), BalanceMovement.Kind.RETURNED,
             old_days - req.days, timezone.localdate(), reason=req.number, request=req, actor=actor)
    from .compute import recompute_after
    recompute_after(req.employee, new_end + dt.timedelta(days=1), old_end)
    return req


def _after_change(req: LeaveRequest) -> None:
    from .compute import recompute_after
    recompute_after(req.employee, req.starts_on, req.ends_on)


# ── Supporting document ─────────────────────────────────────────────────────────────────────
MAGIC = {b"%PDF": "pdf", b"\xff\xd8\xff": "jpg", b"\x89PNG": "png"}


@transaction.atomic
def attach(*, actor, req: LeaveRequest, upload) -> LeaveRequest:
    """F12 — type and size checked on the content, not only the name (T12)."""
    require(actor, perms.REQUEST_FOR_OTHERS, req.employee, allow_self=True)
    if req.status in (S.REJECTED, S.CANCELLED):
        raise InvalidTransition(req.status, "attach")
    ext = upload.name.rsplit(".", 1)[-1].lower() if "." in upload.name else ""
    head = upload.read(8)
    upload.seek(0)
    if ext not in ALLOWED_EXT or not any(head.startswith(m) for m in MAGIC):
        raise ValidationError({"file": [_("PDF, JPEG or PNG only.")]})
    if upload.size > as_int("attachment.max_size_mb", req.entity_id) * 1024 * 1024:
        raise ValidationError({"file": [_("File too large.")]})
    req.attachment.save(f"{uuid.uuid4().hex}.{ext}", upload, save=False)
    req.attachment_name = upload.name[:255]
    req.save(update_fields=["attachment", "attachment_name", "updated_at"])
    audit.log(actor=actor, action="attendance.attachment_added", obj=req, data={})
    return req


def can_read_reason(user, req: LeaveRequest) -> bool:
    """RG21 — confidential reasons and documents: the employee and HR only."""
    if not req.absence_type.confidential:
        return True
    return is_self(user, req.employee) or can(user, perms.VIEW_CONFIDENTIAL, req.employee)


# ── Delegation ──────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def delegate(*, actor, entity_id: int, delegate_id: int, starts_on: dt.date, ends_on: dt.date) -> ApprovalDelegation:
    """F13 — a manager hands their approvals to someone for a period."""
    if ends_on < starts_on:
        raise ValidationError({"ends_on": [_("The end is before the start.")]})
    if delegate_id == getattr(actor, "pk", None):
        raise ValidationError({"delegate": [_("Choose another person.")]})
    d = ApprovalDelegation.objects.create(entity_id=entity_id, delegator=actor, delegate_id=delegate_id,
                                          starts_on=starts_on, ends_on=ends_on, created_by=actor_or_none(actor))
    audit.log(actor=actor, action="attendance.delegation_created", obj=d, data={"delegate": delegate_id})
    return d


# ── Collective absence ──────────────────────────────────────────────────────────────────────
@transaction.atomic
def collective(*, actor, employees, absence_type: AbsenceType, starts_on: dt.date, ends_on: dt.date,
               reason: str) -> dict:
    """F18 — one approved request per employee; failures are listed without blocking the others."""
    key = uuid.uuid4().hex[:12]
    done, errors = 0, []
    for e in employees:
        try:
            with transaction.atomic():
                require(actor, perms.REQUEST_FOR_OTHERS, e)
                req, _w = create_request(actor=actor, employee=e, submit=False,
                                         data={"absence_type": absence_type, "starts_on": starts_on,
                                               "ends_on": ends_on, "reason": reason})
                req.collective_key = key
                req.save(update_fields=["collective_key"])
                submit_request(actor=actor, req=req)
                req.manager_by = req.hr_by = actor
                req.manager_at = req.hr_at = timezone.now()
                req.status = S.APPROVED
                req.save()
                if absence_type.deducts_balance:
                    move(balance_for(e, absence_type, starts_on), BalanceMovement.Kind.TAKEN, -req.days, starts_on,
                         reason=req.number, request=req, actor=actor, key=f"take-{req.pk}")
                _after_change(req)
                events.emit(events.LEAVE_APPROVED, request_id=str(req.pk), employee_id=str(e.pk),
                            entity_id=e.entity_id, user_id=e.user_id, type=absence_type.code,
                            type_name=absence_type.name, starts_on=str(starts_on), ends_on=str(ends_on),
                            days=str(req.days))
                done += 1
        except (ValidationError, InvalidTransition, Exception) as exc:   # noqa: BLE001 — reported per employee
            errors.append({"employee": e.full_name, "error": _error_text(exc)})
    audit.log(actor=actor, action="attendance.collective_absence", obj=absence_type,
              data={"key": key, "done": done, "errors": len(errors)})
    return {"key": key, "created": done, "errors": errors}


def _error_text(exc: Exception) -> str:
    if isinstance(exc, ValidationError):
        return " ".join(str(m) for msgs in getattr(exc, "message_dict", {"": exc.messages}).values() for m in msgs)
    return str(exc)


def team_requests(qs, params) -> object:
    if st := params.get("status"):
        qs = qs.filter(status__in=st.split(","))
    if e := params.get("employee"):
        qs = qs.filter(employee_id=e)
    if t := params.get("type"):
        qs = qs.filter(absence_type__code=t)
    if start := params.get("from"):
        qs = qs.filter(ends_on__gte=start)
    if end := params.get("to"):
        qs = qs.filter(starts_on__lte=end)
    return qs.filter(~Q(status=S.DRAFT) | Q(created_by_id=params.get("_user")))
