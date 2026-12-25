"""Rules of module 48 v0.2 (docs/02-fonctionnalites.md, RG01–RG18)."""

from __future__ import annotations

import calendar
import datetime as dt
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit, sequences
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import assign_number, bill, collect, emit, payload, require

from .models import (
    STATES,
    Allocation,
    ChargeExpense,
    ChargeSettlement,
    DepositDeduction,
    Incident,
    IndexValue,
    Inspection,
    Lease,
    ManagementMandate,
    OwnerStatement,
    OwnerStatementLine,
    Property,
    Reminder,
    ReminderLevel,
    RentCall,
    RentRevision,
    TenantPayment,
)

M = "property_rental"
CENT = Decimal("0.01")
ZERO = Decimal("0")
MONTHS = {"monthly": 1, "quarterly": 3, "yearly": 12}
RUNNING = ("active", "notice")
OPEN = ("due", "partial")


def _p(key: str, entity_id: int):
    return get_setting(M, key, entity=entity_id)


def _d(value, default="0") -> Decimal:
    return Decimal(str(value if value not in (None, "") else default))


def _date(value, default: dt.date | None = None) -> dt.date:
    if isinstance(value, dt.date):
        return value
    return dt.date.fromisoformat(value) if value else (default or timezone.localdate())


def q(x: Decimal) -> Decimal:
    return x.quantize(CENT, ROUND_HALF_UP)


def add_months(d: dt.date, months: int) -> dt.date:
    y, m = divmod(d.month - 1 + months, 12)
    year, month = d.year + y, m + 1
    return d.replace(year=year, month=month, day=min(d.day, calendar.monthrange(year, month)[1]))


# ── RG12 mandates and properties ──────────────────────────────────────────────────────────────


def validate_mandate(m: ManagementMandate) -> None:
    require(ZERO <= m.fee_rate <= 100, "RG12", _("The fee rate is a percentage."), "fee_rate")
    require(1 <= m.payout_day <= 28, "RG12", _("The payout day is between 1 and 28."), "payout_day")
    require(not m.end_date or m.end_date > m.start_date, "RG12", _("The mandate ends after it starts."), "end_date")
    assign_number(m, module=M, setting="numbering.mandate_pattern", name="mandate", on=m.start_date)


def validate_property(p: Property) -> None:
    """RG12 a managed property belongs to the owner of its mandate (the owner is taken from it)."""
    if p.mandate_id:
        require(p.mandate.state == "active", "RG12", _("The mandate is ended."), "mandate_id")
        p.owner_id = p.mandate.owner_id
    require(not p.parent_id or p.parent_id != p.pk, "RG01", _("A property cannot contain itself."), "parent_id")


def end_mandate(m: ManagementMandate, actor, data) -> ManagementMandate:
    ensure_perm(actor, f"{M}.change_managementmandate", entity_id=m.entity_id)
    m.state, m.end_date = "ended", _date(data.get("on"))
    m.save(update_fields=["state", "end_date"])
    audit.log(actor=actor, action="end", obj=m, data={"on": m.end_date.isoformat()})
    return m


# ── RG01–RG09, RG14 leases ────────────────────────────────────────────────────────────────────


def validate_lease(lease: Lease) -> None:
    """RG08 deposit ≤ P04 months of rent; RG01 a lettable unit (not a whole building with units)."""
    cap = int(_p("deposit.max_months", lease.entity_id))
    require(
        lease.deposit <= lease.rent * cap,
        "RG08",
        _("The deposit exceeds %(n)s months of rent.") % {"n": cap},
        "deposit",
    )
    require(not lease.property.units.exists(), "RG01", _("Let a unit, not the whole building."), "property")
    if lease.index_series_id and lease.index_base is None:
        last = IndexValue.objects.filter(series_id=lease.index_series_id, period__lte=lease.start_date).first()
        lease.index_base = last.value if last else None


def guard_activate(lease: Lease, actor, data) -> None:
    """RG01 one running lease; RG09 signed check-in (P05); RG14 a guarantee when P08 requires it."""
    require(
        not Lease.objects.filter(property_id=lease.property_id, status__in=RUNNING).exclude(pk=lease.pk).exists(),
        "RG01",
        _("This property already has a running lease."),
    )
    require(lease.rent > 0, "RG02", _("The rent must be positive."), "rent")
    if _p("inspection.required", lease.entity_id):
        require(
            lease.inspections.filter(kind="entry", signed_by_tenant=True).exists(),
            "RG09",
            _("A check-in inspection signed by the tenant is required."),
        )
    if _p("guarantee.required", lease.entity_id) and lease.kind == "residential":
        require(lease.guarantor_id or lease.guarantees.exists(), "RG14", _("This lease needs a guarantee (guarantor)."))


def effect_activate(lease: Lease, actor, data) -> None:
    Property.objects.filter(pk=lease.property_id).update(status=Property.Status.LET)
    if lease.deposit and _p("deposit.call_on_activation", lease.entity_id):
        RentCall.objects.create(
            entity_id=lease.entity_id,
            lease=lease,
            kind="deposit",
            label=_("Security deposit"),
            period_start=lease.start_date,
            period_end=lease.start_date,
            due_date=lease.start_date,
            total=lease.deposit,
            created_by=actor,
        )


def effect_notice(lease: Lease, actor, data) -> None:
    """RG07 end date = notice date + notice period."""
    lease.notice_date = _date(data.get("on"))
    lease.end_date = add_months(lease.notice_date, lease.notice_months)


def compare_inspections(lease: Lease) -> list[dict]:
    """RG09 elements worse at check-out than at check-in (or missing)."""
    entry = lease.inspections.filter(kind="entry").first()
    exit_ = lease.inspections.filter(kind="exit").first()
    if not exit_:
        return []
    before = {(i.room, i.element): i.state for i in entry.items.all()} if entry else {}
    out = []
    for item in exit_.items.all():
        was = before.get((item.room, item.element), "good")
        if STATES[item.state] < STATES[was]:
            out.append(
                {
                    "item_id": item.pk,
                    "room": item.room,
                    "element": item.element,
                    "entry": was,
                    "exit": item.state,
                    "notes": item.notes,
                }
            )
    return out


def degradations_text(lease: Lease) -> str:
    return "; ".join(f"{d['room']} / {d['element']} : {d['entry']} → {d['exit']}" for d in compare_inspections(lease))


def lease_arrears(lease: Lease) -> Decimal:
    calls = lease.rent_calls.filter(status__in=OPEN).exclude(kind="deposit")
    return sum((c.balance for c in calls), ZERO)


def guard_end(lease: Lease, actor, data) -> None:
    """RG07 check-out recorded; RG08 refund = deposit − motivated deductions − arrears (≥ 0)."""
    require(lease.inspections.filter(kind="exit").exists(), "RG07", _("Record the check-out inspection first."))
    listed = lease.deductions.aggregate(s=Sum("amount"))["s"] or ZERO
    deductions = _d(data.get("deductions")) + listed
    held = lease.deposit_received or lease.deposit
    require(ZERO <= deductions <= held, "RG08", _("Deductions exceed the deposit."), "deductions")
    if _p("deposit.motivated_deductions", lease.entity_id) and _d(data.get("deductions")):
        require(bool((data.get("deduction_reason") or "").strip()), "RG08", _("Give the reason of each deduction."))
    if reason := (data.get("deduction_reason") or "").strip():
        DepositDeduction.objects.create(
            entity_id=lease.entity_id, lease=lease, reason=reason, amount=_d(data.get("deductions"))
        )
    lease.deposit_deductions = deductions
    lease.deposit_refunded = held - deductions
    unpaid = lease_arrears(lease)
    if unpaid and data.get("offset_arrears", True):
        offset = min(unpaid, lease.deposit_refunded)
        lease.deposit_refunded -= offset
        lease.deposit_deductions += offset


def effect_end(lease: Lease, actor, data) -> None:
    lease.end_date = lease.end_date or timezone.localdate()
    Property.objects.filter(pk=lease.property_id).update(status=Property.Status.AVAILABLE)


def refund_deposit(lease: Lease, actor, data) -> Lease:
    """RG08 the refund is paid (date and reference); its delay is watched by `daily` (P11)."""
    ensure_perm(actor, f"{M}.end_lease", entity_id=lease.entity_id)
    require(lease.status == "ended", "RG08", _("The lease is not ended."))
    require(lease.deposit_refunded_on is None, "RG08", _("The deposit is already refunded."))
    lease.deposit_refunded_on = _date(data.get("on"))
    lease.save(update_fields=["deposit_refunded_on"])
    audit.log(actor=actor, action="refund_deposit", obj=lease, data={"amount": str(lease.deposit_refunded)})
    emit(f"{M}.deposit.refunded", payload(lease, actor, amount=str(lease.deposit_refunded)))
    return lease


@transaction.atomic
def index_rent(lease: Lease, actor, data) -> Lease:
    """RG06 yearly revision on the anniversary: by index (new / base) or by rate; capped by P09."""
    ensure_perm(actor, f"{M}.change_lease", entity_id=lease.entity_id)
    today = _date(data.get("on"))
    last = lease.last_indexed_on or lease.start_date
    require(
        lease.status in RUNNING and add_months(last, 12) <= today,
        "RG06",
        _("Indexation happens once a year, on the anniversary."),
    )
    old, index_new = lease.rent, None
    if lease.index_series_id:
        value = IndexValue.objects.filter(series_id=lease.index_series_id, period__lte=today).first()
        require(value is not None and bool(lease.index_base), "RG06", _("The index value of the period is missing."))
        index_new = value.value
        new = q(old * index_new / lease.index_base)
    else:
        new = q(old * (1 + lease.indexation_rate / 100))
    cap = _d(_p("revision.cap_percent", lease.entity_id))
    capped = bool(cap) and new > q(old * (1 + cap / 100))
    if capped:
        new = q(old * (1 + cap / 100))
    RentRevision.objects.create(
        entity_id=lease.entity_id,
        lease=lease,
        effective_on=add_months(last, 12),
        old_rent=old,
        new_rent=new,
        index_old=lease.index_base,
        index_new=index_new,
        capped=capped,
        created_by=actor,
    )
    lease.rent, lease.last_indexed_on = new, add_months(last, 12)
    if index_new is not None:
        lease.index_base = index_new
    lease.save(update_fields=["rent", "last_indexed_on", "index_base"])
    audit.log(actor=actor, action="index", obj=lease, data={"from": str(old), "to": str(new)})
    emit(f"{M}.rent.revised", payload(lease, actor, old=str(old), new=str(new)))
    return lease


# ── RG02–RG05 rent calls and payments ─────────────────────────────────────────────────────────


def period_of(lease: Lease, on: dt.date) -> tuple[dt.date, dt.date]:
    months = MONTHS[lease.periodicity]
    start = dt.date(on.year, ((on.month - 1) // months) * months + 1, 1)
    return start, add_months(start, months) - dt.timedelta(days=1)


def prorata(lease: Lease, start: dt.date, end: dt.date) -> Decimal:
    """RG03 share of the period covered by the lease (first and last periods)."""
    days = (end - start).days + 1
    covered_start = max(start, lease.start_date)
    covered_end = min(end, lease.end_date) if lease.end_date else end
    covered = max((covered_end - covered_start).days + 1, 0)
    return Decimal(covered) / Decimal(days)


@transaction.atomic
def issue_rent_call(lease: Lease, *, on: dt.date, actor) -> RentCall | None:
    """RG02–RG04 one call per lease and period (idempotent), prorated, invoiced via module 17."""
    ensure_perm(actor, f"{M}.issue_rentcall", entity_id=lease.entity_id)
    lease = Lease.objects.select_for_update().get(pk=lease.pk)
    if lease.status not in RUNNING:
        return None
    start, end = period_of(lease, on)
    if lease.end_date and start > lease.end_date:
        return None
    existing = RentCall.objects.filter(lease=lease, kind="rent", period_start=start).first()
    if existing:
        return existing
    share = prorata(lease, start, end)
    rent, charges = q(lease.rent * share), q(lease.charges * share)
    call = RentCall(
        entity_id=lease.entity_id,
        lease=lease,
        period_start=start,
        period_end=end,
        rent=rent,
        charges=charges,
        total=rent + charges,
        created_by=actor,
        due_date=start.replace(day=lease.payment_day),
    )
    if _p("invoice.enabled", lease.entity_id):
        lines = [
            {
                "label": _("Rent %(p)s") % {"p": start.strftime("%m/%Y")},
                "quantity": 1,
                "unit_price": rent,
                "tax_rate": _p("invoice.rent_tax_rate", lease.entity_id),
            }
        ]
        if charges:
            lines.append({"label": _("Charges"), "quantity": 1, "unit_price": charges, "tax_rate": 0})
        call.invoice = bill(
            entity_id=lease.entity_id,
            customer=lease.tenant,
            lines=lines,
            actor=actor,
            origin=f"{M}.lease:{lease.pk}",
        )
        call.total = call.invoice.total
    call.save()
    emit(f"{M}.rent_call.issued", payload(call, actor, lease=lease.number, total=str(call.total)))
    _use_credit(lease, actor)
    return call


def issue_all(*, entity_id: int, on: dt.date, actor) -> int:
    """Scheduled task (1st of the month): calls of every running lease."""
    n = 0
    for lease in Lease.objects.filter(entity_id=entity_id, status__in=RUNNING):
        before = RentCall.objects.filter(lease=lease).count()
        issue_rent_call(lease, on=on, actor=actor)
        n += RentCall.objects.filter(lease=lease).count() - before
    return n


def _settle(call: RentCall, amount: Decimal, actor, *, method: str = "cash", reference: str = "") -> RentCall:
    """Apply `amount` to one call: invoice collected, status, receipt number when paid in full."""
    if call.invoice_id and method != "credit":
        collect(call.invoice, amount=amount, actor=actor, method=method, reference=reference)
    call.amount_paid += amount
    call.status = RentCall.Status.PAID if call.balance == 0 else RentCall.Status.PARTIAL
    if call.status == RentCall.Status.PAID and call.kind == "rent":
        call.receipt_number = sequences.next_number(
            name=f"{M}.receipt",
            pattern=_p("numbering.receipt_pattern", call.entity_id),
            entity=call.entity,
            on=timezone.localdate(),
            reset="yearly",
        )
        emit(f"{M}.rent.paid", payload(call, actor, receipt=call.receipt_number))
    if call.status == RentCall.Status.PAID and call.kind == "deposit":
        Lease.objects.filter(pk=call.lease_id).update(deposit_received=call.total)
    call.save(update_fields=["amount_paid", "status", "receipt_number"])
    return call


def _allocate(pay: TenantPayment, actor) -> int:
    """RG05 oldest open call first (deposit first, then by due date); the rest stays as credit."""
    n = 0
    calls = (
        RentCall.objects.select_for_update().filter(lease_id=pay.lease_id, status__in=OPEN).order_by("due_date", "pk")
    )
    for call in sorted(calls, key=lambda c: (c.kind != "deposit", c.due_date, c.pk)):
        left = pay.unallocated
        if left <= 0:
            break
        part = min(left, call.balance)
        Allocation.objects.create(entity_id=pay.entity_id, payment=pay, call=call, amount=part, created_by=actor)
        _settle(call, part, actor, method=pay.method, reference=pay.reference)
        pay.allocated += part
        n += 1
    pay.save(update_fields=["allocated"])
    return n


def _use_credit(lease: Lease, actor) -> None:
    for pay in TenantPayment.objects.filter(lease=lease).order_by("date", "pk"):
        if pay.unallocated > 0:
            _allocate(pay, actor)


@transaction.atomic
def receive_payment(lease: Lease, actor, data) -> TenantPayment:
    """F06 money from the tenant, allocated automatically (RG05)."""
    ensure_perm(actor, f"{M}.collect_rentcall", entity_id=lease.entity_id)
    amount = _d(data.get("amount"))
    require(amount > 0, "RG05", _("The amount must be positive."), "amount")
    pay = TenantPayment(
        entity_id=lease.entity_id,
        lease=lease,
        date=_date(data.get("date")),
        amount=amount,
        method=data.get("method") or "cash",
        reference=data.get("reference") or "",
        created_by=actor,
    )
    assign_number(pay, module=M, setting="numbering.payment_pattern", name="payment", on=pay.date)
    pay.save()
    _allocate(pay, actor)
    audit.log(actor=actor, action="receive", obj=pay, data={"amount": str(amount)})
    emit(f"{M}.payment.received", payload(pay, actor, amount=str(amount), lease=lease.number))
    return pay


@transaction.atomic
def pay_rent(call: RentCall, actor, data) -> RentCall:
    """RG05 payment of one call; paid in full → receipt number (quittance), partial → no receipt."""
    call = RentCall.objects.select_for_update().get(pk=call.pk)
    ensure_perm(actor, f"{M}.collect_rentcall", entity_id=call.entity_id)
    amount = _d(data.get("amount") or call.balance)
    require(call.status in OPEN, "RG05", _("This rent call is closed."))
    require(ZERO < amount <= call.balance, "RG05", _("The amount exceeds the balance."), "amount")
    pay = TenantPayment(
        entity_id=call.entity_id,
        lease_id=call.lease_id,
        date=_date(data.get("date")),
        amount=amount,
        allocated=amount,
        method=data.get("method") or "cash",
        reference=data.get("reference") or "",
        created_by=actor,
    )
    assign_number(pay, module=M, setting="numbering.payment_pattern", name="payment", on=pay.date)
    pay.save()
    Allocation.objects.create(entity_id=call.entity_id, payment=pay, call=call, amount=amount, created_by=actor)
    call = _settle(call, amount, actor, method=pay.method, reference=pay.reference)
    audit.log(actor=actor, action="pay", obj=call, data={"amount": str(amount)})
    return call


def cancel_call(call: RentCall, actor, data) -> RentCall:
    ensure_perm(actor, f"{M}.issue_rentcall", entity_id=call.entity_id)
    require(call.status == "due" and call.amount_paid == 0, "RG04", _("Only an unpaid call can be cancelled."))
    reason = (data.get("reason") or "").strip()
    require(bool(reason), "RG04", _("A reason is required."), "reason")
    call.status, call.status_reason = RentCall.Status.CANCELLED, reason
    call.save(update_fields=["status", "status_reason"])
    audit.log(actor=actor, action="cancel", obj=call, data={"reason": reason})
    return call


# ── RG10 reminders ────────────────────────────────────────────────────────────────────────────


@transaction.atomic
def send_reminders(*, entity_id: int, on: dt.date | None = None, actor) -> int:
    """RG10 the highest level reached by the delay, once per level; its fee becomes a call."""
    on = on or timezone.localdate()
    levels = list(ReminderLevel.objects.filter(entity_id=entity_id, is_active=True).order_by("days_late"))
    n = 0
    calls = RentCall.objects.filter(entity_id=entity_id, status__in=OPEN, due_date__lt=on).exclude(kind="fee")
    for call in calls.select_related("lease"):
        late = (on - call.due_date).days
        reached = [lv for lv in levels if lv.days_late <= late]
        if not reached or call.reminders.filter(level=reached[-1]).exists():
            continue
        level = reached[-1]
        fee_call = None
        if level.fee:
            fee_call = RentCall.objects.create(
                entity_id=entity_id,
                lease=call.lease,
                kind="fee",
                label=_("Reminder fee %(l)s") % {"l": level.name},
                period_start=on,
                period_end=on,
                due_date=on,
                total=level.fee,
                created_by=actor,
            )
        Reminder.objects.create(
            entity_id=entity_id,
            call=call,
            level=level,
            sent_on=on,
            balance=call.balance,
            fee_call=fee_call,
            created_by=actor,
        )
        RentCall.objects.filter(pk=call.pk).update(reminders_sent=call.reminders_sent + 1)
        emit(f"{M}.reminder.sent", payload(call, actor, level=level.code, balance=str(call.balance)))
        n += 1
    return n


# ── RG15 incidents ────────────────────────────────────────────────────────────────────────────


def validate_incident(inc: Incident) -> None:
    require(
        not inc.equipment_id or inc.equipment.property_id == inc.property_id,
        "RG15",
        _("The equipment belongs to another property."),
        "equipment_id",
    )
    require(
        not inc.lease_id or inc.lease.property_id == inc.property_id,
        "RG15",
        _("The lease is on another property."),
        "lease_id",
    )
    inc.under_warranty = bool(
        inc.equipment_id and inc.equipment.warranty_until and inc.equipment.warranty_until >= timezone.localdate()
    )


def effect_close_incident(inc: Incident, actor, data) -> None:
    """RG15 done; a cost charged to the tenant becomes a call on the lease."""
    inc.done_on = _date(data.get("on"))
    if inc.charged_to == "tenant" and inc.cost and inc.lease_id and not inc.under_warranty:
        RentCall.objects.create(
            entity_id=inc.entity_id,
            lease_id=inc.lease_id,
            kind="fee",
            label=_("Repair: %(t)s") % {"t": inc.title},
            period_start=inc.done_on,
            period_end=inc.done_on,
            due_date=inc.done_on,
            total=inc.cost,
            created_by=actor,
        )


# ── RG11 charges settlement ───────────────────────────────────────────────────────────────────


def _days(a: dt.date, b: dt.date) -> int:
    return max((b - a).days + 1, 0)


def unit_share(unit: Property, entity_id: int) -> Decimal:
    """RG11 share of the building expenses carried by a unit (P15: surface or equal shares)."""
    if not unit.parent_id:
        return Decimal("1")
    siblings = list(Property.objects.filter(parent_id=unit.parent_id, archived_at__isnull=True))
    if _p("charges.building_key", entity_id) == "surface":
        total = sum((s.surface or ZERO for s in siblings), ZERO)
        if total:
            return (unit.surface or ZERO) / total
    return Decimal("1") / Decimal(len(siblings) or 1)


def compute_settlement(lease: Lease, year: int) -> dict:
    """RG11 actual = recoverable expenses of the unit + its share of the building, × days let in the year."""
    y0, y1 = dt.date(year, 1, 1), dt.date(year, 12, 31)
    start, end = max(y0, lease.start_date), min(y1, lease.end_date or y1)
    ratio = Decimal(_days(start, end)) / Decimal(_days(y0, y1))
    share = unit_share(lease.property, lease.entity_id)
    detail, actual = [], ZERO
    rows = ChargeExpense.objects.filter(
        entity_id=lease.entity_id, type__recoverable=True, date__range=(y0, y1)
    ).select_related("type")
    for e in rows.filter(property_id=lease.property_id):
        part = q(e.amount * ratio)
        detail.append({"type": e.type.code, "label": e.label or e.type.name, "amount": str(part)})
        actual += part
    if lease.property.parent_id:
        for e in rows.filter(property_id=lease.property.parent_id):
            part = q(e.amount * share * ratio)
            detail.append({"type": e.type.code, "label": e.label or e.type.name, "amount": str(part), "building": True})
            actual += part
    provisions = (
        lease.rent_calls.filter(kind="rent", period_start__range=(y0, y1))
        .exclude(status="cancelled")
        .aggregate(s=Sum("charges"))["s"]
        or ZERO
    )
    return {"provisions": provisions, "actual": actual, "balance": actual - provisions, "detail": detail}


@transaction.atomic
def settle_charges(lease: Lease, actor, data) -> ChargeSettlement:
    """F09 yearly settlement: + balance → call to the tenant, − balance → credit used on the next calls."""
    ensure_perm(actor, f"{M}.issue_rentcall", entity_id=lease.entity_id)
    require(lease.charges_mode == "provision", "RG11", _("Flat charges are not settled."))
    year = int(data.get("year") or timezone.localdate().year - 1)
    require(
        not ChargeSettlement.objects.filter(lease=lease, year=year, state="issued").exists(),
        "RG11",
        _("This year is already settled."),
    )
    r = compute_settlement(lease, year)
    st, _created = ChargeSettlement.objects.update_or_create(
        lease=lease,
        year=year,
        defaults={
            "entity_id": lease.entity_id,
            "provisions": r["provisions"],
            "actual": r["actual"],
            "balance": r["balance"],
            "detail": r["detail"],
            "state": "issued",
        },
    )
    today = timezone.localdate()
    if r["balance"] > 0:
        st.call = RentCall.objects.create(
            entity_id=lease.entity_id,
            lease=lease,
            kind="settlement",
            label=_("Charges settlement %(y)s") % {"y": year},
            period_start=dt.date(year, 1, 1),
            period_end=dt.date(year, 12, 31),
            due_date=today + dt.timedelta(days=30),
            charges=r["balance"],
            total=r["balance"],
            created_by=actor,
        )
        st.save(update_fields=["call"])
    elif r["balance"] < 0:
        pay = TenantPayment(
            entity_id=lease.entity_id,
            lease=lease,
            date=today,
            amount=-r["balance"],
            method="credit",
            reference=f"REGUL-{year}",
            created_by=actor,
        )
        assign_number(pay, module=M, setting="numbering.payment_pattern", name="payment", on=today)
        pay.save()
        _allocate(pay, actor)
    emit(f"{M}.charges.settled", payload(st, actor, year=year, balance=str(r["balance"])))
    return st


# ── RG13 owner statements ─────────────────────────────────────────────────────────────────────


def _month(on: dt.date) -> tuple[dt.date, dt.date]:
    start = on.replace(day=1)
    return start, add_months(start, 1) - dt.timedelta(days=1)


@transaction.atomic
def build_statement(m: ManagementMandate, actor, data) -> OwnerStatement:
    """RG13 collected (allocations of the month on the mandate's properties, deposits excluded)
    − fees (P: rate × rent or rent + charges) − owner expenses (incidents done, non-recoverable charges)."""
    ensure_perm(actor, f"{M}.add_ownerstatement", entity_id=m.entity_id)
    start, end = _month(_date(data.get("month")))
    st = OwnerStatement.objects.filter(mandate=m, period_start=start).first()
    require(st is None or st.status == "draft", "RG13", _("This statement is already validated."))
    st = st or OwnerStatement(entity_id=m.entity_id, mandate=m, period_start=start, period_end=end, created_by=actor)
    st.save()
    st.lines.all().delete()
    props = list(m.properties.all())
    allocs = (
        Allocation.objects.filter(
            call__lease__property__in=props, payment__date__range=(start, end), call__kind__in=["rent", "settlement"]
        )
        .exclude(payment__method="credit")
        .select_related("call__lease__property")
    )
    collected = fees_base = ZERO
    for a in allocs:
        collected += a.amount
        rent_part = (
            a.amount if m.fee_basis == "rent_charges" or not a.call.total else q(a.amount * a.call.rent / a.call.total)
        )
        fees_base += rent_part
        OwnerStatementLine.objects.create(
            entity_id=m.entity_id,
            statement=st,
            kind="income",
            label=f"{a.call.lease.property.code} — {a.call}",
            amount=a.amount,
            property=a.call.lease.property,
        )
    fees = q(fees_base * m.fee_rate / 100)
    if fees:
        OwnerStatementLine.objects.create(
            entity_id=m.entity_id, statement=st, kind="fee", label=_("Management fees"), amount=-fees
        )
    expenses = ZERO
    for inc in Incident.objects.filter(
        property__in=props, status="done", charged_to="owner", done_on__range=(start, end), cost__gt=0
    ):
        expenses += inc.cost
        OwnerStatementLine.objects.create(
            entity_id=m.entity_id,
            statement=st,
            kind="expense",
            label=inc.title,
            amount=-inc.cost,
            property=inc.property,
        )
    for e in ChargeExpense.objects.filter(
        property__in=props, type__recoverable=False, date__range=(start, end)
    ).select_related("type"):
        expenses += e.amount
        OwnerStatementLine.objects.create(
            entity_id=m.entity_id,
            statement=st,
            kind="expense",
            label=e.label or e.type.name,
            amount=-e.amount,
            property=e.property,
        )
    st.collected, st.fees, st.expenses = collected, fees, expenses
    st.net = collected - fees - expenses
    st.save(update_fields=["collected", "fees", "expenses", "net"])
    return st


def guard_validate_statement(st: OwnerStatement, actor, data) -> None:
    require(st.lines.exists(), "RG13", _("The statement is empty."))
    assign_number(st, module=M, setting="numbering.statement_pattern", name="statement", on=st.period_end)


def guard_pay_statement(st: OwnerStatement, actor, data) -> None:
    require(st.net >= 0, "RG13", _("A negative statement is carried forward, not paid."))
    st.paid_on = _date(data.get("on"))
    st.payment_reference = (data.get("reference") or "")[:60]


# ── Reports and scheduled task ────────────────────────────────────────────────────────────────


def arrears(*, entity_id: int, on: dt.date | None = None) -> list[dict]:
    """R01 unpaid calls past due, by tenant (with days late and reminder level)."""
    on = on or timezone.localdate()
    out = []
    for c in RentCall.objects.filter(entity_id=entity_id, status__in=OPEN, due_date__lt=on).select_related(
        "lease__tenant", "lease__property"
    ):
        last = c.reminders.select_related("level").first()
        out.append(
            {
                "lease": c.lease.number,
                "tenant": str(c.lease.tenant),
                "property": c.lease.property.code,
                "kind": c.kind,
                "period": c.period_start.isoformat(),
                "balance": c.balance,
                "days_late": (on - c.due_date).days,
                "reminder": last.level.code if last else "",
            }
        )
    return out


def occupancy(*, entity_id: int) -> dict:
    """R02 occupancy rate of lettable units."""
    units = Property.objects.filter(entity_id=entity_id, units__isnull=True, archived_at__isnull=True).distinct()
    total, let = units.count(), units.filter(status="let").count()
    return {"units": total, "let": let, "rate": round(let * 100 / total, 1) if total else 0.0}


def rent_roll(*, entity_id: int) -> list[dict]:
    """R03 état locatif: every unit with its lease, rent, charges, deposit and balance."""
    out = []
    units = Property.objects.filter(entity_id=entity_id, units__isnull=True, archived_at__isnull=True).distinct()
    for p in units.select_related("owner").order_by("code"):
        lease = p.leases.filter(status__in=RUNNING).select_related("tenant").first()
        out.append(
            {
                "property": p.code,
                "owner": str(p.owner or ""),
                "status": p.status,
                "lease": lease.number if lease else "",
                "tenant": str(lease.tenant) if lease else "",
                "rent": lease.rent if lease else ZERO,
                "charges": lease.charges if lease else ZERO,
                "deposit": lease.deposit_received or lease.deposit if lease else ZERO,
                "balance": lease_arrears(lease) if lease else ZERO,
            }
        )
    return out


def deposits_held(*, entity_id: int) -> dict:
    """R05 deposits held for running leases and refunds still to pay."""
    running = Lease.objects.filter(entity_id=entity_id, status__in=RUNNING)
    to_refund = Lease.objects.filter(entity_id=entity_id, status="ended", deposit_refunded_on__isnull=True)
    return {
        "held": sum((le.deposit_received or le.deposit for le in running), ZERO),
        "to_refund": sum((le.deposit_refunded for le in to_refund), ZERO),
        "leases_to_refund": [le.number for le in to_refund if le.deposit_refunded > 0],
    }


def daily(*, entity_id: int, on: dt.date | None = None, actor) -> dict:
    """Scheduled task: rent calls on the 1st, reminders, alerts (deposits, lease ends, guarantees)."""
    on = on or timezone.localdate()
    out = {"calls": issue_all(entity_id=entity_id, on=on, actor=actor) if on.day == 1 else 0}
    out["reminders"] = send_reminders(entity_id=entity_id, on=on, actor=actor)
    late = on - dt.timedelta(days=int(_p("deposit.refund_days", entity_id)))
    overdue = Lease.objects.filter(
        entity_id=entity_id, status="ended", deposit_refunded_on__isnull=True, end_date__lt=late, deposit_refunded__gt=0
    )
    for lease in overdue:
        emit(f"{M}.deposit.refund_overdue", payload(lease, actor, amount=str(lease.deposit_refunded)))
    out["deposits_overdue"] = overdue.count()
    ending = Lease.objects.filter(
        entity_id=entity_id, status__in=RUNNING, end_date__range=(on, on + dt.timedelta(days=60))
    )
    for lease in ending:
        emit(f"{M}.lease.ending", payload(lease, actor, end=lease.end_date.isoformat()))
    out["ending"] = ending.count()
    return out


def sign_inspection(insp: Inspection, actor, data) -> Inspection:
    ensure_perm(actor, f"{M}.change_inspection", entity_id=insp.entity_id)
    insp.signed_by_tenant = True
    insp.save(update_fields=["signed_by_tenant"])
    return insp


def copy_entry_items(insp: Inspection, actor, data) -> int:
    """F05 the check-out starts from the check-in list (same rooms and elements, state to fill)."""
    ensure_perm(actor, f"{M}.change_inspection", entity_id=insp.entity_id)
    require(insp.kind == "exit", "RG09", _("Only a check-out copies the check-in list."))
    entry = insp.lease.inspections.filter(kind="entry").first()
    require(entry is not None, "RG09", _("There is no check-in inspection."))
    n = 0
    for item in entry.items.all():
        _obj, created = insp.items.get_or_create(
            room=item.room,
            element=item.element,
            defaults={"entity_id": insp.entity_id, "state": item.state, "created_by": actor},
        )
        n += created
    return n


def deduct_degradations(lease: Lease, actor, data) -> int:
    """RG08 one deduction per degraded element, with the amount given per item id."""
    ensure_perm(actor, f"{M}.end_lease", entity_id=lease.entity_id)
    amounts = data.get("amounts") or {}
    n = 0
    for d in compare_inspections(lease):
        amount = _d(amounts.get(str(d["item_id"])))
        if amount > 0:
            DepositDeduction.objects.create(
                entity_id=lease.entity_id,
                lease=lease,
                reason=f"{d['room']} / {d['element']} : {d['entry']} → {d['exit']}",
                amount=amount,
                item_id=d["item_id"],
                created_by=actor,
            )
            n += 1
    return n
