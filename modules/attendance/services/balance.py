"""SD06 — balances: accrual (RG18, RG19), carry-over and expiry (RG27), adjustments (RG28, SoD3)."""
from __future__ import annotations

import calendar
import datetime as dt
from decimal import ROUND_HALF_UP, Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.hr import interface as hr
from modules.hr.models import Employee
from omni.core import audit
from omni.core.errors import InvalidTransition

from .. import events
from .. import permissions as perms
from ..models import AbsenceType, AccrualRule, AttendanceDay, BalanceMovement, LeaveBalance, LeaveRequest
from ..settings import as_decimal, as_int
from .common import actor_or_none, require

PENDING = (LeaveRequest.Status.SUBMITTED, LeaveRequest.Status.MANAGER_APPROVED)
TWO = Decimal("0.01")


def reference_period(entity_id: int, on: dt.date) -> tuple[dt.date, dt.date]:
    """Reference period (12 months) containing `on`, starting on the month P12."""
    m = max(1, min(12, as_int("balance.reference_start_month", entity_id) or 1))
    year = on.year if on.month >= m else on.year - 1
    start = dt.date(year, m, 1)
    end_year, end_month = (year + 1, m - 1) if m > 1 else (year, 12)
    end = dt.date(end_year, end_month, calendar.monthrange(end_year, end_month)[1])
    return start, end


def balance_for(employee: Employee, absence_type: AbsenceType, on: dt.date) -> LeaveBalance:
    start, end = reference_period(employee.entity_id, on)
    b, _c = LeaveBalance.objects.get_or_create(employee=employee, absence_type=absence_type, period_start=start,
                                               defaults={"entity_id": employee.entity_id, "period_end": end})
    return b


def figures(balance: LeaveBalance) -> dict:
    """RG22 — earned, taken, pending and available (pending = requests not yet approved)."""
    rows = dict(balance.movements.filter(approved=True).values_list("kind").annotate(s=Sum("days")))
    total = sum((Decimal(v) for v in rows.values()), Decimal("0"))
    pending = LeaveRequest.objects.filter(employee_id=balance.employee_id, absence_type_id=balance.absence_type_id,
                                          status__in=PENDING, starts_on__gte=balance.period_start,
                                          starts_on__lte=balance.period_end).aggregate(s=Sum("days"))["s"] or 0
    earned = sum((Decimal(rows.get(k, 0)) for k in ("initial", "accrual", "carry", "banked")), Decimal("0"))
    return {"absence_type": balance.absence_type.code, "absence_type_name": balance.absence_type.name,
            "unit": balance.absence_type.unit, "period_start": balance.period_start,
            "period_end": balance.period_end, "earned": earned,
            "taken": -Decimal(rows.get("taken", 0)) - Decimal(rows.get("returned", 0)),
            "adjusted": Decimal(rows.get("adjust", 0)), "expired": -Decimal(rows.get("expiry", 0)),
            "balance": total, "pending": Decimal(pending), "available": total - Decimal(pending)}


def available(employee: Employee, absence_type: AbsenceType, on: dt.date) -> Decimal:
    return figures(balance_for(employee, absence_type, on))["available"]


def balances_of(employee: Employee, on: dt.date | None = None) -> list[dict]:
    on = on or timezone.localdate()
    types = AbsenceType.objects.filter(entity_id=employee.entity_id, deducts_balance=True, is_active=True)
    return [figures(balance_for(employee, t, on)) for t in types]


def move(balance: LeaveBalance, kind: str, days: Decimal, on: dt.date, *, reason: str = "", key: str = "",
         request=None, actor=None, approved: bool = True) -> BalanceMovement | None:
    if key and balance.movements.filter(key=key).exists():
        return None
    mv = BalanceMovement.objects.create(entity_id=balance.entity_id, balance=balance, kind=kind,
                                        days=Decimal(days).quantize(TWO), on=on, reason=reason, key=key,
                                        request=request, approved=approved, created_by=actor_or_none(actor),
                                        approved_by=actor_or_none(actor) if approved else None)
    if approved:
        events.emit(events.BALANCE_CHANGED, employee_id=str(balance.employee_id), entity_id=balance.entity_id,
                    absence_type=balance.absence_type.code, kind=kind, days=str(mv.days))
    return mv


# ── Accrual ─────────────────────────────────────────────────────────────────────────────────
def month_validated(employee: Employee, year: int, month: int) -> bool:
    """RG19 — service days of the month (base 30) ≥ P11; unjustified, unpaid non-service and suspended days count
    against it."""
    first = dt.date(year, month, 1)
    dim = calendar.monthrange(year, month)[1]
    last = dt.date(year, month, dim)
    start = max(first, employee.hired_on or first)
    end = min(last, employee.left_on or last)
    if end < start:
        return False
    in_service = (end - start).days + 1
    days = AttendanceDay.objects.filter(employee=employee, date__gte=start, date__lte=end)
    lost = days.filter(status__in=[AttendanceDay.Status.ABSENT, AttendanceDay.Status.SUSPENDED]).count()
    lost += days.filter(absence_type__counts_as_service=False).count()
    threshold = Decimal(as_int("accrual.min_days_per_month", employee.entity_id)) * dim / 30
    return Decimal(in_service - lost) >= threshold


def rule_days(rule: AccrualRule, employee: Employee, sit: dict, on: dt.date) -> Decimal:
    """RG18 — days earned this month by one rule (base + yearly bonus spread over 12 months)."""
    if rule.contract_kind and sit.get("contract_kind") != rule.contract_kind:
        return Decimal("0")
    if rule.sex and employee.sex != rule.sex:
        return Decimal("0")
    seniority = hr.seniority_months(employee, on)
    if seniority < rule.min_seniority_months:
        return Decimal("0")
    if rule.max_age and employee.birth_date and employee.age_on(on) >= rule.max_age:
        return Decimal("0")
    children = int(sit.get("children_in_charge") or 0)
    if children < rule.min_children:
        return Decimal("0")
    days = Decimal(rule.days_per_month)
    if rule.bonus_days:
        if rule.bonus_every_years:
            days += Decimal(rule.bonus_days) * (seniority // (12 * rule.bonus_every_years)) / 12
        elif rule.min_children:
            days += Decimal(rule.bonus_days) * children / 12
    return days


@transaction.atomic
def accrue_month(entity_id: int, year: int, month: int) -> int:
    """F07/F08 — monthly accrual of the month just ended (idempotent key per month)."""
    last = dt.date(year, month, calendar.monthrange(year, month)[1])
    rules = list(AccrualRule.objects.filter(entity_id=entity_id, is_active=True,
                                            absence_type__is_active=True).select_related("absence_type"))
    if not rules:
        return 0
    n = 0
    for employee in hr.working_employees(entity_id, last).select_related("employee_type"):
        sit = hr.situation(employee.pk, last) or {}
        if not sit.get("in_force") or not month_validated(employee, year, month):
            continue
        per_type: dict[int, Decimal] = {}
        for r in rules:
            per_type[r.absence_type_id] = per_type.get(r.absence_type_id, Decimal("0")) + rule_days(r, employee,
                                                                                                    sit, last)
        for type_id, days in per_type.items():
            if days <= 0:
                continue
            atype = next(r.absence_type for r in rules if r.absence_type_id == type_id)
            bal = balance_for(employee, atype, last)
            caps = [r.annual_cap for r in rules if r.absence_type_id == type_id and r.annual_cap]
            if caps:
                earned = bal.movements.filter(kind="accrual").aggregate(s=Sum("days"))["s"] or Decimal("0")
                days = max(Decimal("0"), min(days, min(caps) - earned))
            if move(bal, BalanceMovement.Kind.ACCRUAL, days.quantize(TWO, ROUND_HALF_UP), last,
                    reason=f"{year}-{month:02d}", key=f"acc-{year}-{month:02d}"):
                n += 1
    return n


@transaction.atomic
def carry_over(entity_id: int, new_start: dt.date) -> int:
    """RG27 — at the start of a reference period, carry the rest (≤ P14) and expire the surplus."""
    cap = as_decimal("balance.carry_max_days", entity_id)
    n = 0
    prev_end = new_start - dt.timedelta(days=1)
    for bal in LeaveBalance.objects.filter(entity_id=entity_id, period_end=prev_end).select_related(
            "employee", "absence_type"):
        rest = figures(bal)["balance"]
        if rest <= 0:
            continue
        carried = min(rest, cap)
        move(bal, BalanceMovement.Kind.EXPIRY, -rest, prev_end, reason=_("End of the reference period"),
             key=f"close-{bal.period_start}")
        if carried > 0:
            new = balance_for(bal.employee, bal.absence_type, new_start)
            move(new, BalanceMovement.Kind.CARRY, carried, new_start, reason=str(bal.period_start),
                 key=f"carry-{bal.period_start}")
        n += 1
    return n


@transaction.atomic
def expire_carried(entity_id: int, on: dt.date) -> int:
    """RG27 — carried days not taken within P15 months expire (0 = never)."""
    months = as_int("balance.carry_expiry_months", entity_id)
    if not months:
        return 0
    n = 0
    for mv in BalanceMovement.objects.filter(entity_id=entity_id, kind="carry", approved=True).select_related(
            "balance"):
        y, m = divmod(mv.on.month - 1 + months, 12)
        due = dt.date(mv.on.year + y, m + 1, 1)
        if due > on:
            continue
        taken = -(mv.balance.movements.filter(kind__in=["taken", "returned"], on__lt=due).aggregate(
            s=Sum("days"))["s"] or Decimal("0"))
        left = min(mv.days - taken, figures(mv.balance)["balance"])
        if left > 0 and move(mv.balance, BalanceMovement.Kind.EXPIRY, -left, due,
                             reason=_("Carried days expired"), key=f"exp-{mv.pk}"):
            n += 1
    return n


# ── Adjustments ─────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def adjust(*, actor, employee: Employee, absence_type: AbsenceType, days: Decimal, reason: str,
           on: dt.date | None = None, kind: str = BalanceMovement.Kind.ADJUST) -> BalanceMovement:
    """F08 — RG28: beyond P13 days the adjustment waits for a second person (SoD3)."""
    require(actor, perms.ADJUST_BALANCE, employee)
    if not reason.strip():
        raise ValidationError({"reason": [_("A reason is required.")]})
    if not absence_type.deducts_balance or absence_type.entity_id != employee.entity_id:
        raise ValidationError({"absence_type": [_("This type has no balance.")]})
    on = on or timezone.localdate()
    big = abs(Decimal(days)) > as_decimal("balance.adjust_second_approval_days", employee.entity_id)
    mv = move(balance_for(employee, absence_type, on), kind, Decimal(days), on, reason=reason, actor=actor,
              approved=not big)
    audit.log(actor=actor, action="attendance.balance_adjusted", obj=employee,
              data={"type": absence_type.code, "days": str(days), "pending": big})
    return mv  # type: ignore[return-value]


@transaction.atomic
def approve_adjustment(*, actor, movement: BalanceMovement) -> BalanceMovement:
    require(actor, perms.ADJUST_BALANCE, movement.balance.employee)
    if movement.approved:
        raise InvalidTransition("approved", "approve")
    if movement.created_by_id == getattr(actor, "pk", None) and not getattr(actor, "is_superuser", False):
        raise ValidationError({"__all__": [_("SoD3: the author of an adjustment cannot approve it.")]})
    movement.approved, movement.approved_by = True, actor
    movement.save(update_fields=["approved", "approved_by", "updated_at"])
    events.emit(events.BALANCE_CHANGED, employee_id=str(movement.balance.employee_id),
                entity_id=movement.entity_id, absence_type=movement.balance.absence_type.code, kind=movement.kind,
                days=str(movement.days))
    return movement
