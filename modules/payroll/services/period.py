"""F08, F09, F10, F12, F13, F16 — period life cycle: open → calculated → validated → closed (docs/05-etats.md)."""
from __future__ import annotations

import calendar
import datetime as dt
import hashlib
import json
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.hr import interface as hr
from modules.hr.models import Employee
from omni.core import audit, sequences
from omni.core.errors import InvalidTransition
from omni.core.models import Entity

from .. import events
from .. import permissions as perms
from ..models import PayAnomaly, PayItem, PayPeriod, Payslip, PayslipLine, VariableElement
from ..settings import as_bool, as_decimal, as_int, mapping, setting
from .common import actor_or_none, holders, notify, require
from .engine import Result, compute
from .references import apply_scale, scale_at

S = PayPeriod.Status


# ── Opening (F09, RG08) ─────────────────────────────────────────────────────────────────────
@transaction.atomic
def open_period(*, actor, entity_id: int, year: int, month: int) -> PayPeriod:
    require(actor, perms.PREPARE, entity_id)
    if PayPeriod.objects.filter(entity_id=entity_id).exclude(status=S.CLOSED).exists():
        raise ValidationError({"__all__": [_("A period is already open: close it first (RG08).")]})
    start = dt.date(year, month, 1)
    if PayPeriod.objects.filter(entity_id=entity_id, starts_on=start).exists():
        raise ValidationError({"__all__": [_("This period already exists.")]})
    last = PayPeriod.objects.filter(entity_id=entity_id).order_by("-starts_on").first()
    if last and start < last.starts_on:
        raise ValidationError({"__all__": [_("A period cannot be opened before the last closed one.")]})
    end = dt.date(year, month, calendar.monthrange(year, month)[1])
    day = min(as_int("payment.day", entity_id) or 28, end.day)
    p = PayPeriod.objects.create(entity_id=entity_id, starts_on=start, ends_on=end,
                                 payment_date=dt.date(year, month, day), created_by=actor_or_none(actor))
    audit.log(actor=actor, action="payroll.period_opened", obj=p, data={"month": str(start)})
    return p


def current_period(entity_id: int) -> PayPeriod | None:
    return PayPeriod.objects.filter(entity_id=entity_id).exclude(status=S.CLOSED).first()


def population(period: PayPeriod) -> list[Employee]:
    """Employees present at least one day of the period (hired before its end, not left before its start)."""
    return list(Employee.objects.filter(entity_id=period.entity_id, hired_on__lte=period.ends_on).filter(
        Q(left_on__isnull=True) | Q(left_on__gte=period.starts_on)).exclude(status="draft")
        .order_by("last_name", "first_names"))


# ── F08: takeover of 33 Présences and 78 Planning ──────────────────────────────────────────
def sync_inputs(period: PayPeriod, employees: list[Employee]) -> int:
    """Replace the variables of source attendance / shifts with the current figures (mapping P06)."""
    ids = [e.pk for e in employees]
    VariableElement.objects.filter(period=period, employee_id__in=ids,
                                   source__in=[VariableElement.Source.ATTENDANCE,
                                               VariableElement.Source.SHIFTS]).delete()
    maps = mapping(period.entity_id)
    items = {i.code: i for i in PayItem.objects.filter(entity_id=period.entity_id, is_active=True)}
    rows = []
    feeds = []
    from omni.core.activation import is_enabled
    if is_enabled("attendance", period.entity_id):
        from modules.attendance import interface as att
        feeds.append((VariableElement.Source.ATTENDANCE, att.payroll_inputs(ids, period.starts_on, period.ends_on)))
    if is_enabled("shifts", period.entity_id):
        try:
            from modules.shifts import interface as shf
        except ImportError:                                   # module 78 not installed
            shf = None
        if shf:
            feeds.append((VariableElement.Source.SHIFTS, shf.payroll_inputs(ids, period.starts_on, period.ends_on)))
    for source, data in feeds:
        for emp_id, values in data.items():
            for key, qty in values.items():
                item = items.get(maps.get(key, ""))
                if item and qty:
                    rows.append(VariableElement(entity_id=period.entity_id, period=period, employee_id=emp_id,
                                                item=item, quantity=qty, source=source, note=key))
    VariableElement.objects.bulk_create(rows)
    return len(rows)


# ── F10 / F12: calculation and checks ───────────────────────────────────────────────────────
def _checks(period: PayPeriod, res: Result) -> list[tuple[str, bool, str]]:
    entity_id = period.entity_id
    out = list(dict.fromkeys(res.anomalies))
    if res.net < 0:
        out.append(("A02", True, _("Negative net pay.")))
    from .references import constant_at
    smig = constant_at(entity_id, "SMIG", period.ends_on)
    salary = Decimal(res.situation.get("salary") or 0)
    weekly = Decimal(res.situation.get("weekly_hours") or 40)
    if smig and salary < smig.value * min(weekly, Decimal(40)) / 40:
        out.append(("A03", True, _("Base salary below the minimum wage (SMIG).")))
    seizable = scale_at(entity_id, "QUOTITE", period.ends_on)
    voluntary = sum((ln.amount for ln in res.lines if ln.item.kind == PayItem.Kind.DEDUCTION), Decimal("0"))
    if seizable and voluntary > apply_scale(seizable, res.net + voluntary):
        out.append(("A04", True, _("Deductions exceed the seizable part of the pay.")))
    if not res.employee.social_security_number:
        out.append(("A05", False, _("No social security number in the HR file.")))
    previous = Payslip.objects.filter(employee=res.employee, period__status=S.CLOSED,
                                      period__starts_on__lt=period.starts_on).order_by("-period__starts_on").first()
    gap = as_decimal("checks.net_gap_percent", entity_id)
    if previous and gap and previous.net and abs(res.net - previous.net) * 100 / previous.net > gap:
        out.append(("A06", False, _("Net pay differs by more than %(g)s %% from last month.") % {"g": gap}))
    if res.unverified:
        out.append(("A08", as_bool("checks.block_unverified", entity_id),
                    _("Values to verify used: %(c)s.") % {"c": ", ".join(sorted(res.unverified))}))
    return out


def _save(period: PayPeriod, res: Result) -> Payslip:
    e = res.employee
    final = bool(e.left_on and period.starts_on <= e.left_on <= period.ends_on)
    slip, _c = Payslip.objects.update_or_create(period=period, employee=e, defaults={
        "entity_id": period.entity_id, "kind": Payslip.Kind.FINAL if final else Payslip.Kind.NORMAL,
        "unit_id_at": e.unit_id, "situation": res.situation, "paid_days": res.paid_days, "gross": res.gross,
        "deductions": res.deductions, "net": res.net, "employer_charges": res.employer_charges,
        "bases": {k: str(v) for k, v in res.bases.items()}, "computed_at": timezone.now()})
    slip.lines.all().delete()
    PayslipLine.objects.bulk_create(PayslipLine(
        payslip=slip, item=ln.item, code=ln.item.code, label=ln.label, kind=ln.item.kind, order=ln.item.order,
        printable=ln.item.printable, base=ln.base, quantity=ln.quantity, rate=ln.rate, employer_rate=ln.employer_rate,
        amount=ln.amount, employer_amount=ln.employer_amount, trace=ln.trace) for ln in res.lines)
    for code, blocking, message in _checks(period, res):
        PayAnomaly.objects.create(entity_id=period.entity_id, period=period, payslip=slip, employee=e, code=code,
                                  blocking=blocking, message=message[:300])
    return slip


@transaction.atomic
def calculate(*, actor, period: PayPeriod, employee_ids: list | None = None) -> dict:
    """F10 — (re)compute the payslips of the population (idempotent); RG07 attendance closed (P07)."""
    require(actor, perms.PREPARE, period.entity_id)
    if period.status not in (S.OPEN, S.CALCULATED):
        raise InvalidTransition(period.status, S.CALCULATED)
    if as_bool("import.require_closed_attendance", period.entity_id):
        from modules.attendance import interface as att
        if not att.period_closed(period.entity_id, period.starts_on):
            raise ValidationError({"__all__": [_("Close the attendance period first (RG07), or simulate.")]})
    employees = population(period)
    if employee_ids:
        wanted = {str(i) for i in employee_ids}
        employees = [e for e in employees if str(e.pk) in wanted]
    sync_inputs(period, employees)
    PayAnomaly.objects.filter(period=period, employee__in=employees).delete()
    done = excluded = 0
    for e in employees:
        res = compute(e, period)
        if res is None:
            Payslip.objects.filter(period=period, employee=e).delete()
            PayAnomaly.objects.create(entity_id=period.entity_id, period=period, employee=e, code="A01",
                                      blocking=False, message=_("No contract in force: excluded."))
            excluded += 1
            continue
        _save(period, res)
        done += 1
    period.status, period.calculated_by, period.calculated_at = S.CALCULATED, actor_or_none(actor), timezone.now()
    period.save(update_fields=["status", "calculated_by", "calculated_at", "updated_at"])
    audit.log(actor=actor, action=events.CALCULATED, obj=period, data={"payslips": done, "excluded": excluded})
    events.emit(events.CALCULATED, entity_id=period.entity_id, period_id=str(period.pk), payslips=done)
    notify("N02", entity_id=period.entity_id, title=_("Payroll %(p)s ready to validate") % {"p": period},
           recipients=holders(period.entity_id, perms.VALIDATE), actor=actor)
    return {"payslips": done, "excluded": excluded,
            "blocking": PayAnomaly.objects.filter(period=period, blocking=True, acknowledged_at__isnull=True).count()}


def simulate(*, actor, employee: Employee, period: PayPeriod, overrides: dict | None = None) -> Result | None:
    """F10 — same engine, nothing written (allowed even if attendance is not closed)."""
    require(actor, perms.PREPARE, employee.entity_id)
    return compute(employee, period, overrides=overrides)


@transaction.atomic
def acknowledge(*, actor, anomaly: PayAnomaly, note: str) -> PayAnomaly:
    """F12 — a non-blocking anomaly may be acknowledged with a comment."""
    require(actor, perms.PREPARE, anomaly.entity_id)
    if anomaly.blocking:
        raise ValidationError({"__all__": [_("A blocking anomaly is fixed at its source, then recomputed.")]})
    if not note.strip():
        raise ValidationError({"note": [_("A comment is required.")]})
    anomaly.acknowledged_by, anomaly.acknowledged_at, anomaly.note = actor_or_none(actor), timezone.now(), note
    anomaly.save(update_fields=["acknowledged_by", "acknowledged_at", "note", "updated_at"])
    return anomaly


# ── F13: validation and closing ─────────────────────────────────────────────────────────────
@transaction.atomic
def validate(*, actor, period: PayPeriod) -> PayPeriod:
    require(actor, perms.VALIDATE, period.entity_id)
    if period.status != S.CALCULATED:
        raise InvalidTransition(period.status, S.VALIDATED)
    if actor is not None and period.calculated_by_id == actor.pk:
        raise ValidationError({"__all__": [_("SoD1: the person who calculated the payroll cannot validate it.")]})
    if PayAnomaly.objects.filter(period=period, blocking=True).exists():                      # RG14
        raise ValidationError({"__all__": [_("Blocking anomalies remain (RG14).")]})
    period.status, period.validated_by, period.validated_at = S.VALIDATED, actor_or_none(actor), timezone.now()
    period.save(update_fields=["status", "validated_by", "validated_at", "updated_at"])
    audit.log(actor=actor, action=events.VALIDATED, obj=period)
    events.emit(events.VALIDATED, entity_id=period.entity_id, period_id=str(period.pk))
    return period


@transaction.atomic
def unvalidate(*, actor, period: PayPeriod) -> PayPeriod:
    """Back to calculated before closing (a correction is still needed)."""
    require(actor, perms.VALIDATE, period.entity_id)
    if period.status != S.VALIDATED:
        raise InvalidTransition(period.status, S.CALCULATED)
    period.status = S.CALCULATED
    period.save(update_fields=["status", "updated_at"])
    return period


def fingerprint(slip: Payslip) -> str:
    """S39 — SHA-256 of the frozen content of the payslip."""
    body = {"number": slip.number, "employee": str(slip.employee_id), "period": str(slip.period.starts_on),
            "gross": str(slip.gross), "net": str(slip.net), "employer": str(slip.employer_charges),
            "lines": [[ln.code, str(ln.base), str(ln.rate), str(ln.amount), str(ln.employer_amount)]
                      for ln in slip.lines.order_by("order", "code", "pk")]}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


@transaction.atomic
def close(*, actor, period: PayPeriod) -> PayPeriod:
    """F13 — gapless numbering (RG12), fingerprint, frozen declarations, period closed for ever (RG13)."""
    require(actor, perms.CLOSE, period.entity_id)
    period = PayPeriod.objects.select_for_update().get(pk=period.pk)
    if period.status != S.VALIDATED:
        raise InvalidTransition(period.status, S.CLOSED)
    entity = Entity.objects.get(pk=period.entity_id)
    pattern = str(setting("numbering.payslip_pattern", period.entity_id))
    slips = list(period.payslips.select_related("employee", "period").order_by("employee__last_name",
                                                                               "employee__first_names"))
    for slip in slips:
        slip.number = sequences.next_number(name="payroll.payslip", pattern=pattern, entity=entity,
                                            on=period.ends_on)
        slip.content_hash = fingerprint(slip)
        slip.save(update_fields=["number", "content_hash", "updated_at"])
    from .declarations import build_all
    build_all(period)
    period.status, period.closed_by, period.closed_at = S.CLOSED, actor_or_none(actor), timezone.now()
    period.save(update_fields=["status", "closed_by", "closed_at", "updated_at"])
    totals = {"gross": str(sum((s.gross for s in slips), Decimal("0"))),
              "net": str(sum((s.net for s in slips), Decimal("0"))),
              "employer_charges": str(sum((s.employer_charges for s in slips), Decimal("0")))}
    audit.log(actor=actor, action=events.CLOSED, obj=period, data={"payslips": len(slips), **totals})
    events.emit(events.CLOSED, entity_id=period.entity_id, period_id=str(period.pk), month=str(period.starts_on),
                payment_date=str(period.payment_date), payslips=[
                    {"employee_id": str(s.employee_id), "number": s.number, "net": str(s.net)} for s in slips],
                **totals)
    notify("N03", entity_id=period.entity_id, title=_("Payroll %(p)s closed") % {"p": period},
           recipients=holders(period.entity_id, perms.VIEW), actor=actor)
    if as_bool("distribution.auto", period.entity_id):
        distribute(actor=actor, period=period)
    return period


def distribute(*, actor, period: PayPeriod) -> int:
    """F16 — mark the payslips distributed and tell each employee (N04)."""
    require(actor, perms.CLOSE, period.entity_id)
    if period.status != S.CLOSED:
        raise InvalidTransition(period.status, "distributed")
    n = 0
    for slip in period.payslips.filter(distributed_at__isnull=True).select_related("employee"):
        slip.distributed_at = timezone.now()
        slip.save(update_fields=["distributed_at", "updated_at"])
        if slip.employee.user_id:
            notify("N04", entity_id=period.entity_id, title=_("Your payslip %(p)s is available") % {"p": period},
                   recipients={slip.employee.user_id}, link="/payroll/me", actor=actor)
        n += 1
    return n


def employee_of(user, entity_id: int) -> Employee | None:
    return hr.employee_for_user(user.pk, entity_id) if getattr(user, "pk", None) else None
