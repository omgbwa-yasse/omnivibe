"""Rules of module 68 (RG01–RG21): see docs/02-fonctionnalites.md."""
from __future__ import annotations

import datetime as dt
import math
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import F, Q, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.permissions import ensure_perm, has_perm
from omni.core.settings import get_setting
from omni.vertical import add_months, bill, collect, emit, payload, require

from .models import (Bill, BillLine, BillPayment, ClientCheck, ConflictCheck, Deadline, Disbursement, EngagementLetter,
                     Matter, MatterTeam, Rate, TimeEntry, TrustTransaction)

M = "professional_firm"
ZERO = Decimal("0")


def _p(key, e):
    return get_setting(M, key, entity=e)


def _r(x) -> Decimal:
    return Decimal(x).quantize(Decimal("1"), ROUND_HALF_UP)


# ── Intake ──────────────────────────────────────────────────────────────────────────────────────
def check_conflicts(m: Matter, actor=None, data=None) -> list[dict]:
    """F01 RG01 conflict of interest: the client or an opposing party already appears on the other side of
    another matter of the firm (all entities of the organisation if P02)."""
    qs = Matter.objects.exclude(pk=m.pk)
    if not _p("conflict.organisation_wide", m.entity_id):
        qs = qs.filter(entity_id=m.entity_id)
    adverse = set(m.opposing.values_list("pk", flat=True)) | set(
        m.parties.filter(role__in=ADVERSE).values_list("contact_id", flat=True))
    ours = {m.client_id} | set(m.parties.filter(role__in=["co_client", "related"]).values_list("contact_id", flat=True))
    hits = []
    cond = (Q(opposing__in=ours) | Q(parties__contact__in=ours, parties__role__in=ADVERSE) | Q(client_id__in=adverse)
            | Q(parties__contact__in=adverse, parties__role="co_client"))
    for other in qs.filter(cond).distinct():
        theirs_adverse = set(other.opposing.values_list("pk", flat=True)) | set(
            other.parties.filter(role__in=ADVERSE).values_list("contact_id", flat=True))
        hits.append({"matter": other.number, "title": other.title,
                     "why": _("Client is adverse there") if theirs_adverse & ours else _("Adverse party is a client")})
    if actor is not None:
        Matter.objects.filter(pk=m.pk).update(conflict_hits=hits, conflict_checked_by=actor)
        ConflictCheck.objects.create(entity_id=m.entity_id, matter=m, hits=hits, created_by=actor)
    return hits


ADVERSE = ["adverse", "adverse_counsel"]


def guard_open(m: Matter, actor, data) -> None:
    """RG01 open only after a conflict check without hits, or with a waiver by a partner (perm
    waive_conflict) and its reason; RG02 signed engagement letter required (P03)."""
    require(m.conflict_checked_by_id, "RG01", _("Run the conflict check first."))
    if m.conflict_hits:
        require(data.get("waiver") and has_perm(actor, f"{M}.waive_conflict", entity_id=m.entity_id), "RG01",
                _("Conflict of interest: a partner's waiver is required."))
        m.status_reason = _("Conflict waived: %(r)s") % {"r": data.get("waiver")}
        last = m.conflict_checks.order_by("-created_at").first()
        if last:
            ConflictCheck.objects.filter(pk=last.pk).update(waived_by=actor, waiver_reason=data["waiver"])
    if _p("engagement.required", m.entity_id):
        require(m.engagement_signed_on or m.letters.filter(status="signed").exists(), "RG02",
                _("The engagement letter is not signed."), "engagement_signed_on")
    if _p("kyc.required", m.entity_id):
        require(client_identified(m.entity_id, m.client_id), "RG12",
                _("Identify the client first (identity, beneficial owners)."), "client")
    m.opened_on = timezone.localdate()
    if not m.team.filter(user=m.responsible).exists():
        MatterTeam.objects.create(entity_id=m.entity_id, matter=m, user=m.responsible, role="partner",
                                  created_by=actor)


# ── Client identification (RG12) ────────────────────────────────────────────────────────────────
def client_identified(entity_id: int, client_id: int, on: dt.date | None = None) -> bool:
    on = on or timezone.localdate()
    return ClientCheck.objects.filter(entity_id=entity_id, client_id=client_id, status="approved",
                                      valid_until__gte=on).exists()


def validate_check(c: ClientCheck) -> None:
    """RG12 validity: P15 months, half for a high risk or a politically exposed person."""
    months = int(_p("kyc.validity_months", c.entity_id))
    if c.pep or c.risk == "high":
        months = max(months // 2, 1)
    c.valid_until = add_months(c.checked_on, months)
    require(bool(c.id_document.strip()), "RG12", _("Record the identity document or register number."), "id_document")


def guard_approve_check(c: ClientCheck, actor, data) -> None:
    """RG12 approved by another person; a politically exposed person or a high risk needs the perm approve_kyc."""
    require(c.created_by_id != actor.pk, "RG12", _("The person who identified the client cannot approve."))
    if c.pep or c.risk == "high":
        ensure_perm(actor, f"{M}.approve_kyc", entity_id=c.entity_id)
        require(bool(c.funds_origin), "RG12", _("Record the origin of funds."), "funds_origin")
    c.approved_by = actor


# ── Engagement letters (RG13) ───────────────────────────────────────────────────────────────────
def validate_letter(lt: EngagementLetter) -> None:
    if not lt.pk:
        lt.version = (lt.matter.letters.aggregate(v=models_max("version"))["v"] or 0) + 1


def models_max(f):
    from django.db.models import Max
    return Max(f)


def guard_sign_letter(lt: EngagementLetter, actor, data) -> None:
    """RG13 the signed letter states the matter's fee arrangement; it replaces the previous signed one."""
    require(lt.fee_mode == lt.matter.fee_mode, "RG13", _("The letter's fee arrangement differs from the matter's."),
            "fee_mode")
    lt.document = (data.get("document") or lt.document or "").strip()[:150]
    require(bool(lt.document), "RG13", _("Give the reference of the signed document."), "document")
    lt.signed_on = dt.date.fromisoformat(data["date"]) if data.get("date") else timezone.localdate()
    EngagementLetter.objects.filter(matter=lt.matter, status="signed").exclude(pk=lt.pk).update(
        status="terminated", status_reason=_("Replaced by version %(v)s") % {"v": lt.version})
    Matter.objects.filter(pk=lt.matter_id).update(engagement_signed_on=lt.signed_on)


def guard_close(m: Matter, actor, data) -> None:
    """RG03 a matter is closed only with no unbilled time or disbursement and no funds left in trust."""
    require(not m.time.filter(status__in=["draft", "approved"], billable=True).exists()
            and not m.disbursements.filter(bill__isnull=True).exists(), "RG03", _("Unbilled work remains."))
    require(trust_balance(m) == 0, "RG03", _("Client funds are still held in trust."))
    require(not m.deadlines.filter(done_on__isnull=True).exists(), "RG03", _("Open deadlines remain."))
    m.closed_on = timezone.localdate()


# ── Time ────────────────────────────────────────────────────────────────────────────────────────
def rate_for(user, m: Matter, on: dt.date) -> Decimal:
    """RG04 rate: the person's rate for the practice area, else the person's rate, else P05."""
    qs = Rate.objects.filter(entity_id=m.entity_id, user=user, valid_from__lte=on).order_by("-valid_from")
    r = qs.filter(area=m.area).first() or qs.filter(area__isnull=True).first()
    return r.hourly if r else Decimal(str(_p("rate.default_hourly", m.entity_id)))


def validate_time(t: TimeEntry) -> None:
    """RG05 time on an open matter only, not in the future, not before the lock period (P06 days);
    billable time is rounded up to the increment (P04 minutes)."""
    if t.status != "draft":
        return
    m = t.matter
    require(m.status == "open", "RG05", _("The matter is not open."), "matter")
    today = timezone.localdate()
    require(t.date <= today, "RG05", _("Time cannot be entered in the future."), "date")
    require((today - t.date).days <= int(_p("time.lock_days", t.entity_id)), "RG05",
            _("This period is locked."), "date")
    if _p("team.restrict_time", t.entity_id):
        require(m.team.filter(user=t.user).exists(), "RG11", _("Only the matter's team records time."), "user")
    if not t.pk and t.activity_id and not t.activity.billable:
        t.billable = False
    step = int(_p("time.increment_minutes", t.entity_id))
    t.billed_minutes = math.ceil(t.minutes / step) * step if t.billable else 0
    t.rate = rate_for(t.user, m, t.date)
    t.amount = _r(t.rate * t.billed_minutes / 60)
    if t.phase_id:
        require(t.phase.matter_id == m.pk and not t.phase.done, "RG20", _("Phase closed or of another matter."),
                "phase")
        if t.phase.budget and _p("budget.block", t.entity_id):
            used = t.phase.time.exclude(pk=t.pk).aggregate(s=Sum("amount"))["s"] or ZERO
            require(used + t.amount <= t.phase.budget, "RG20",
                    _("Phase budget exceeded (%(u)s of %(b)s).") % {"u": used + t.amount, "b": t.phase.budget},
                    "minutes")


def guard_approve_time(t: TimeEntry, actor, data) -> None:
    """RG15 with P13, time is approved by someone other than the person who worked."""
    if _p("time.four_eyes", t.entity_id):
        require(t.user_id != actor.pk, "RG15", _("One does not approve one's own time."))
    t.approved_by = actor


def validate_disbursement(d: Disbursement) -> None:
    """RG21 the type sets the VAT; a receipt is required from P16; only on an open matter."""
    if d.bill_id:
        return
    require(d.matter.status in ("open", "suspended"), "RG21", _("The matter is not open."), "matter")
    require(d.amount > 0, "RG21", _("Positive amount required."), "amount")
    if not d.pk and d.type_id:
        d.taxable = d.type.taxable
    require(d.amount < Decimal(str(_p("disbursement.receipt_from", d.entity_id))) or bool(d.receipt), "RG21",
            _("Give the receipt reference."), "receipt")


# ── Trust funds ─────────────────────────────────────────────────────────────────────────────────
def trust_balance(m: Matter) -> Decimal:
    s = m.trust.aggregate(i=Sum("amount", filter=Q(kind__in=IN_KINDS)), o=Sum("amount", filter=~Q(kind__in=IN_KINDS)))
    return (s["i"] or ZERO) - (s["o"] or ZERO)


@transaction.atomic
def transfer_trust(m: Matter, actor, data) -> TrustTransaction:
    """RG18 client funds move only between matters of the same client."""
    ensure_perm(actor, f"{M}.trust_withdraw", entity_id=m.entity_id)
    to = Matter.objects.get(pk=data["to_matter_id"], entity_id=m.entity_id)
    require(to.client_id == m.client_id and to.pk != m.pk, "RG18",
            _("Funds move only between matters of the same client."), "to_matter_id")
    amount = Decimal(str(data["amount"]))
    out = post_trust(m, actor, {"kind": "transfer_out", "amount": amount, "reference": to.number})
    post_trust(to, actor, {"kind": "transfer_in", "amount": amount, "reference": m.number})
    return out


IN_KINDS = ("deposit", "transfer_in")


@transaction.atomic
def post_trust(m: Matter, actor, data) -> TrustTransaction:
    """F05 RG06 client funds: the balance of a matter never goes negative and is never mixed with another
    client's; withdrawals need the perm trust_withdraw."""
    kind = data["kind"]
    ensure_perm(actor, f"{M}.trust_{'deposit' if kind in IN_KINDS else 'withdraw'}", entity_id=m.entity_id)
    m = Matter.objects.select_for_update().get(pk=m.pk)
    amount = Decimal(str(data["amount"]))
    require(amount > 0, "RG06", _("Positive amount required."), "amount")
    bal = trust_balance(m)
    if kind not in IN_KINDS:
        require(amount <= bal, "RG06", _("Trust balance insufficient (%(b)s).") % {"b": bal}, "amount")
    bal = bal + amount if kind in IN_KINDS else bal - amount
    t = TrustTransaction.objects.create(entity_id=m.entity_id, matter=m, date=data.get("date") or timezone.localdate(),
                                        kind=kind, amount=amount, reference=data.get("reference", ""),
                                        balance_after=bal, created_by=actor)
    emit("professional_firm.trust.posted", payload(t, actor, matter=m.number, kind=kind, amount=str(amount)))
    return t


# ── Billing ─────────────────────────────────────────────────────────────────────────────────────
def validate_bill(b: Bill) -> None:
    require(b.matter.status in ("open", "suspended"), "RG07", _("The matter is not open."), "matter")
    if not b.pk:
        prepare(b)


def prepare(b: Bill) -> None:
    """F06 pre-bill: approved unbilled time up to the period end (hourly), the fixed fee or the retainer,
    plus unbilled disbursements. RG08 the fixed fee is billed once."""
    m = b.matter
    time = TimeEntry.objects.filter(matter=m, status="approved", billable=True, date__lte=b.period_end)
    if m.fee_mode == "hourly":
        b.fees = time.aggregate(s=Sum("amount"))["s"] or ZERO
    elif m.fee_mode == "fixed":
        already = Bill.objects.filter(matter=m, status="issued").exclude(pk=b.pk).exists()
        b.fees = ZERO if already else m.fixed_fee
    elif m.fee_mode == "subscription":
        b.fees = m.fixed_fee
    else:
        b.fees = ZERO
    b.disbursements_total = Disbursement.objects.filter(matter=m, bill__isnull=True, date__lte=b.period_end) \
        .aggregate(s=Sum("amount"))["s"] or ZERO


@transaction.atomic
def prebill(b: Bill, actor, data=None) -> dict:
    """F06b pre-bill: one line per approved time entry and unbilled disbursement up to the period end, plus the
    fixed fee or retainer; the partner then adjusts the amounts (RG16)."""
    ensure_perm(actor, f"{M}.issue_bill", entity_id=b.entity_id)
    require(b.status == "draft", "RG16", _("Only a draft bill is prepared."))
    b.lines.all().delete()
    m = b.matter
    rows = []
    if m.fee_mode == "hourly":
        for t in TimeEntry.objects.filter(matter=m, status="approved", billable=True, date__lte=b.period_end):
            rows.append(BillLine(entity_id=b.entity_id, bill=b, kind="time", time=t, value=t.amount, amount=t.amount,
                                 description=f"{t.date} — {t.description}"[:500], created_by=actor))
    elif b.fees:
        rows.append(BillLine(entity_id=b.entity_id, bill=b, kind="fee", value=b.fees, amount=b.fees,
                             description=_("Fees — %(t)s") % {"t": m.title}, created_by=actor))
    for d in Disbursement.objects.filter(matter=m, bill__isnull=True, date__lte=b.period_end):
        rows.append(BillLine(entity_id=b.entity_id, bill=b, kind="disbursement", disbursement=d, value=d.amount,
                             amount=d.amount, description=d.label, created_by=actor))
    BillLine.objects.bulk_create(rows)
    return {"lines": len(rows), "value": sum((r.value for r in rows), ZERO)}


def validate_line(ln: BillLine) -> None:
    """RG16 an adjusted line (written down or up) states its reason; a disbursement is billed at cost."""
    require(ln.bill.status == "draft", "RG16", _("The bill is issued."), "bill")
    require(ln.amount >= 0, "RG16", _("The amount cannot be negative."), "amount")
    require(ln.kind != "disbursement" or ln.amount <= ln.value, "RG16",
            _("A disbursement is billed at cost at most."), "amount")
    require(ln.amount == ln.value or bool(ln.adjustment_reason.strip()), "RG16", _("Give the reason of the adjustment."),
            "adjustment_reason")


def guard_issue(b: Bill, actor, data) -> None:
    """RG09 a bill has an amount; RG10 a success fee is allowed only for contingency matters and within
    the agreed rate (P07 cap); RG16 with a pre-bill, the lines give the amounts."""
    if b.lines.exists():
        b.fees = b.lines.filter(kind__in=["time", "fee"]).aggregate(s=Sum("amount"))["s"] or ZERO
        b.disbursements_total = b.lines.filter(kind="disbursement").aggregate(s=Sum("amount"))["s"] or ZERO
    if b.success_fee:
        require(b.matter.fee_mode == "contingency", "RG10", _("No success fee agreed on this matter."))
        require(Decimal(b.matter.success_rate) <= Decimal(str(_p("success_fee.max_rate", b.entity_id))), "RG10",
                _("Success fee rate above the bar's cap."))
    require(b.fees + b.disbursements_total + b.success_fee - b.discount > 0, "RG09", _("Nothing to bill."))


def effect_issue(b: Bill, actor, data) -> None:
    """Invoice through module 17: fees with VAT (P08), disbursements without; then the trust funds are applied
    (P09) and recorded as a payment of the invoice."""
    m, vat = b.matter, Decimal(str(_p("vat.rate", b.entity_id)))
    time = TimeEntry.objects.filter(matter=m, status="approved", billable=True, date__lte=b.period_end)
    disb = Disbursement.objects.filter(matter=m, bill__isnull=True, date__lte=b.period_end)
    lines = []
    pre = list(b.lines.select_related("time", "disbursement"))
    if pre:
        time = TimeEntry.objects.filter(pk__in=[ln.time_id for ln in pre if ln.time_id])
        disb = Disbursement.objects.filter(pk__in=[ln.disbursement_id for ln in pre if ln.disbursement_id])
        for ln in pre:
            if ln.time_id:
                TimeEntry.objects.filter(pk=ln.time_id).update(billed_amount=ln.amount)
    else:
        time.update(billed_amount=F("amount"))
    if b.fees:
        lines.append({"label": _("Fees — %(t)s") % {"t": m.title}, "quantity": 1, "unit_price": b.fees, "tax_rate": vat})
    if b.success_fee:
        lines.append({"label": _("Success fee"), "quantity": 1, "unit_price": b.success_fee, "tax_rate": vat})
    if b.discount:
        lines.append({"label": _("Discount"), "quantity": 1, "unit_price": -b.discount, "tax_rate": vat})
    billed = {ln.disbursement_id: ln.amount for ln in pre if ln.disbursement_id}
    for d in disb:
        amount = billed.get(d.pk, d.amount)
        if amount:
            lines.append({"label": d.label, "quantity": 1, "unit_price": amount, "tax_rate": vat if d.taxable else 0})
    inv = bill(entity_id=b.entity_id, customer=m.client, lines=lines, origin=f"{M}:{m.number}", actor=actor)
    time.update(status="billed", bill=b)
    disb.update(bill=b)
    b.invoice_number = inv.number
    applied = ZERO
    if _p("trust.auto_apply", b.entity_id):
        applied = min(trust_balance(m), inv.total)
        if applied > 0:
            post_trust(m, actor, {"kind": "fees", "amount": applied, "reference": inv.number})
            collect(inv, amount=applied, actor=actor, method="trust", reference=inv.number)
    if applied > 0:
        BillPayment.objects.create(entity_id=b.entity_id, bill=b, date=timezone.localdate(), amount=applied,
                                   method="trust", reference=inv.number, created_by=actor)
    b.trust_applied, b.total, b.paid = applied, inv.total, applied
    Bill.objects.filter(pk=b.pk).update(invoice_number=inv.number, trust_applied=applied, total=inv.total, paid=applied)


@transaction.atomic
def record_payment(b: Bill, actor, data) -> Bill:
    """F07 RG17 payment of an issued bill up to its balance, booked on the module-17 invoice."""
    ensure_perm(actor, f"{M}.issue_bill", entity_id=b.entity_id)
    b = Bill.objects.select_for_update().get(pk=b.pk)
    require(b.status == "issued", "RG17", _("The bill is not issued."))
    amount = Decimal(str(data["amount"]))
    require(0 < amount <= b.total - b.paid, "RG17", _("Above the balance (%(b)s).") % {"b": b.total - b.paid}, "amount")
    from modules.sales.models import SalesDocument
    collect(SalesDocument.objects.get(number=b.invoice_number, kind="invoice"), amount=amount, actor=actor,
            method=data.get("method", "transfer"), reference=data.get("reference", ""))
    BillPayment.objects.create(entity_id=b.entity_id, bill=b, date=timezone.localdate(), amount=amount,
                               method=data.get("method", "transfer"), reference=data.get("reference", ""),
                               created_by=actor)
    b.paid += amount
    b.save(update_fields=["paid"])
    return b


# ── Reports ─────────────────────────────────────────────────────────────────────────────────────
def wip(*, entity_id: int) -> list[dict]:
    """R01 work in progress: unbilled time and disbursements per matter, against the budget."""
    out = []
    for m in Matter.objects.filter(entity_id=entity_id, status__in=["open", "suspended"]).select_related("client"):
        t = m.time.filter(status__in=["draft", "approved"], billable=True).aggregate(s=Sum("amount"))["s"] or ZERO
        d = m.disbursements.filter(bill__isnull=True).aggregate(s=Sum("amount"))["s"] or ZERO
        billed = m.bills.filter(status="issued").aggregate(s=Sum("fees"))["s"] or ZERO
        out.append({"matter": m.number, "client": str(m.client), "unbilled_time": t, "unbilled_disbursements": d,
                    "trust": trust_balance(m), "budget_used": (billed + t) / m.budget * 100 if m.budget else None})
    return out


def realisation(*, entity_id: int, year: int) -> list[dict]:
    """R02 per professional: hours worked, billable hours, value, billed value (realisation rate)."""
    out = {}
    for t in TimeEntry.objects.filter(entity_id=entity_id, date__year=year).select_related("user"):
        r = out.setdefault(t.user_id, {"user": t.user.get_username(), "minutes": 0, "billable": 0, "value": ZERO,
                                       "billed": ZERO})
        r["minutes"] += t.minutes
        r["billable"] += t.billed_minutes
        r["value"] += t.amount
        if t.status == "billed":
            r["billed"] += t.billed_amount
    for r in out.values():
        r["realisation"] = (r["billed"] / r["value"] * 100).quantize(Decimal("0.1")) if r["value"] else None
    return list(out.values())


def deadlines_due(*, entity_id: int, on: dt.date | None = None) -> list[dict]:
    """R03 deadlines to come (within each reminder window) and missed ones."""
    on = on or timezone.localdate()
    out = []
    for d in Deadline.objects.filter(entity_id=entity_id, done_on__isnull=True).select_related("matter"):
        if d.due - dt.timedelta(days=d.remind_days) <= on:
            out.append({"matter": d.matter.number, "title": d.title, "kind": d.kind, "due": d.due,
                        "owner_id": d.owner_id, "missed": d.due < on})
    return sorted(out, key=lambda r: r["due"])


def validate_deadline(d: Deadline) -> None:
    if not d.pk and not d.remind_days:
        d.remind_days = d.matter.area.default_deadline_days


def complete_deadline(d: Deadline, actor, data) -> Deadline:
    """RG19 a deadline done records its outcome; a recurring one (tax return, payroll filing) creates the next."""
    ensure_perm(actor, f"{M}.change_deadline", entity_id=d.entity_id)
    require(d.done_on is None, "RG19", _("Already done."))
    d.done_on = timezone.localdate()
    d.outcome = (data or {}).get("outcome", d.outcome)
    d.save(update_fields=["done_on", "outcome"])
    if d.recurrence and d.matter.status in ("open", "suspended"):
        months = {"monthly": 1, "quarterly": 3, "yearly": 12}[d.recurrence]
        Deadline.objects.create(entity_id=d.entity_id, matter=d.matter, kind=d.kind, title=d.title,
                                due=add_months(d.due, months), owner=d.owner, remind_days=d.remind_days,
                                recurrence=d.recurrence, created_by=actor)
    return d


def receivables(*, entity_id: int, on: dt.date | None = None) -> list[dict]:
    """R04 bills issued and not fully paid, aged 0–30, 31–60, 61–90, > 90 days."""
    on = on or timezone.localdate()
    rows = []
    for b in Bill.objects.filter(entity_id=entity_id, status="issued", total__gt=F("paid")).select_related("matter"):
        days = (on - b.period_end).days
        rows.append({"bill": b.number, "matter": b.matter.number, "client": str(b.matter.client),
                     "balance": b.total - b.paid, "days": days,
                     "bucket": "0-30" if days <= 30 else "31-60" if days <= 60 else "61-90" if days <= 90 else "90+"})
    return rows


def trust_ledger(*, entity_id: int) -> list[dict]:
    """R05 client funds held per client and matter (to reconcile with the trust bank account)."""
    rows = []
    for m in Matter.objects.filter(entity_id=entity_id).select_related("client"):
        bal = trust_balance(m)
        if bal:
            rows.append({"client": str(m.client), "matter": m.number, "balance": bal})
    return rows


def profitability(*, entity_id: int) -> list[dict]:
    """R06 per matter: value of the time worked, fees billed, write-downs, collected."""
    out = []
    for m in Matter.objects.filter(entity_id=entity_id).exclude(status="intake"):
        value = m.time.aggregate(s=Sum("amount"))["s"] or ZERO
        billed = m.bills.filter(status="issued").aggregate(f=Sum("fees"), p=Sum("paid"))
        out.append({"matter": m.number, "mode": m.fee_mode, "time_value": value, "fees_billed": billed["f"] or ZERO,
                    "collected": billed["p"] or ZERO,
                    "write_down": (m.time.filter(status="billed").aggregate(v=Sum("amount"), b=Sum("billed_amount")))})
    for r in out:
        w = r.pop("write_down")
        r["write_down"] = (w["v"] or ZERO) - (w["b"] or ZERO)
    return out


def kyc_due(*, entity_id: int, on: dt.date | None = None) -> list[dict]:
    """R07 clients with open matters whose identification is missing or expires within 30 days."""
    on = on or timezone.localdate()
    rows = []
    for cid in set(Matter.objects.filter(entity_id=entity_id, status__in=["open", "suspended"]).values_list(
            "client_id", flat=True)):
        last = ClientCheck.objects.filter(entity_id=entity_id, client_id=cid, status="approved").order_by(
            "-valid_until").first()
        if last is None or last.valid_until <= on + dt.timedelta(days=30):
            rows.append({"client_id": cid, "valid_until": last.valid_until if last else None})
    return rows


REPORTS = {
    "R01": lambda e, d: wip(entity_id=e),
    "R02": lambda e, d: realisation(entity_id=e, year=int(d.get("year") or timezone.localdate().year)),
    "R03": lambda e, d: deadlines_due(entity_id=e), "R04": lambda e, d: receivables(entity_id=e),
    "R05": lambda e, d: trust_ledger(entity_id=e), "R06": lambda e, d: profitability(entity_id=e),
    "R07": lambda e, d: kyc_due(entity_id=e),
}


def run_report(code: str, *, entity_id: int, actor, data: dict | None = None):
    ensure_perm(actor, f"{M}.view_reports", entity_id=entity_id)
    require(code in REPORTS, "R", _("Unknown report."))
    return REPORTS[code](entity_id, data or {})


def report_action(m, actor, data):
    return run_report(str((data or {}).get("code", "R01")).upper(), entity_id=m.entity_id, actor=actor, data=data)


def daily(*, entity_id: int, on: dt.date | None = None) -> dict:
    """Nightly: reminders of the deadlines entering their window and of missed ones."""
    rows = deadlines_due(entity_id=entity_id, on=on)
    for r in rows:
        emit("professional_firm.deadline.reminder", {"entity_id": entity_id, **{k: str(v) for k, v in r.items()}})
    return {"reminders": len(rows), "kyc_due": len(kyc_due(entity_id=entity_id, on=on))}
