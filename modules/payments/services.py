"""Rules of module 28 and its public interface: `request_payment`, `confirm_payment`, `refund_payment`,
`void_payment`, `allocate`, `payments_for`, `receipt_pdf`. Treasury is reached only through treasury.services.

RG01 amount within the method limits, currency of the treasury account.  RG02 operator reference when required.
RG03 fee = amount × rate + fixed fee.  RG04 treasury movement on confirmation, refund and void.
RG05 an operator reference is used once.  RG06 refunds ≤ amount not yet refunded, with a reason.
RG07 cash payments above the ceiling P03 (country pack) are refused.  RG08 allocations ≤ payment amount.
RG09 the receipt of a payment received is numbered without gap (P02) when it is confirmed.
RG10 a confirmed payment is voided with a reason, only before any refund; its treasury movement is cancelled."""
from __future__ import annotations

import datetime as dt
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import assign_number, emit, payload, require

from .models import Payment, PaymentAllocation, PaymentBatch, PaymentMethod, Refund

M = "payments"
CENT = Decimal("0.01")


def compute_fee(method: PaymentMethod, amount: Decimal) -> Decimal:
    """RG03 fee = amount × rate + fixed fee."""
    return (amount * method.fee_rate / 100 + method.fee_fixed).quantize(CENT, ROUND_HALF_UP)


def validate_payment(p: Payment) -> None:
    """RG01 amount within the method's limits; currency of the treasury account."""
    m = p.method
    require(m.is_active, "RG01", _("This payment method is inactive."), "method")
    require(p.amount > 0 and p.amount >= m.min_amount, "RG01", _("Amount below the method minimum."), "amount")
    require(m.max_amount is None or p.amount <= m.max_amount, "RG01", _("Amount above the method maximum."),
            "amount")
    if m.account_id:
        require(p.currency == m.account.currency, "RG01", _("The currency differs from the account currency."),
                "currency")
    ceiling = Decimal(str(get_setting(M, "cash.max_amount", entity=p.entity_id) or 0))
    require(m.kind != PaymentMethod.Kind.CASH or not ceiling or Decimal(p.amount) <= ceiling, "RG07",
            _("Cash payments are limited to %(max)s: use another method.") % {"max": f"{ceiling:,.0f}"}, "amount")
    p.fee = compute_fee(m, Decimal(p.amount))


def _movement(p: Payment, amount: Decimal, label: str, source_ref: str) -> str:
    """RG04 treasury movement on the method's account (idempotent on source_ref)."""
    if not p.method.account_id:
        return ""
    from modules.treasury.models import MovementCategory
    from modules.treasury.services import record_movement
    code = "sales" if p.direction == "in" else "suppliers"
    if not MovementCategory.objects.filter(entity_id=p.entity_id, code=code, is_active=True).exists():
        code = ""                                       # the entity has not set up its treasury categories
    mv = record_movement(actor=None, account=p.method.account, date=timezone.localdate(), amount=amount,
                         label=label, category_code=code,
                         counterparty=str(p.party) if p.party_id else "", reference=p.reference or p.number,
                         source=M, source_ref=source_ref)
    return str(mv.pk)


def guard_confirm(p: Payment, actor, data: dict) -> None:
    if data.get("reference"):
        p.reference = str(data["reference"])[:100]
    require(not p.method.requires_reference or bool(p.reference), "RG02",
            _("The operator reference is required for this method."), "reference")
    require(not p.reference or not Payment.objects.filter(
        entity_id=p.entity_id, method_id=p.method_id, reference=p.reference,
        status__in=["confirmed", "refunded"]).exclude(pk=p.pk).exists(),
        "RG05", _("This operator reference was already used."), "reference")


def effect_confirm(p: Payment, actor, data: dict) -> None:
    sign = 1 if p.direction == "in" else -1
    p.movement_ref = _movement(p, sign * (p.amount - p.fee), p.label or p.number, str(p.pk))
    if p.direction == Payment.Direction.IN:                                   # RG09
        assign_number(p, module=M, setting="numbering.receipt_pattern", name="receipt", on=p.date,
                      number_field="receipt_number")


def guard_void(p: Payment, actor, data: dict) -> None:
    require(p.refunded_amount == 0, "RG10", _("This payment was partly refunded: refund the rest instead."))


def effect_void(p: Payment, actor, data: dict) -> None:
    """RG10 — cancel the treasury movement of the payment."""
    if p.movement_ref:
        from modules.treasury.models import CashMovement
        from modules.treasury.services import cancel_movement
        mv = CashMovement.objects.filter(pk=p.movement_ref).first()
        if mv is not None and mv.state == CashMovement.State.RECORDED:
            cancel_movement(actor=None, movement=mv, reason=p.status_reason or _("Payment voided"))


# ── Public interface ──────────────────────────────────────────────────────────────────────────

@transaction.atomic
def request_payment(*, entity_id: int, amount: Decimal, method_code: str, actor, source: str = "",
                    source_ref: str = "", party_id=None, direction: str = "in", label: str = "",
                    currency: str | None = None, reference: str = "", date: dt.date | None = None,
                    allocations: list[dict] | None = None) -> Payment:
    """F01 — a business module asks for a payment (cash on delivery, transfer fee, rent...)."""
    ensure_perm(actor, f"{M}.add_payment", entity_id=entity_id)
    method = PaymentMethod.objects.get(entity_id=entity_id, code=method_code)
    p = Payment(entity_id=entity_id, amount=Decimal(str(amount)), method=method, source=source,
                source_ref=str(source_ref), party_id=party_id, direction=direction, label=label,
                reference=reference, date=date or timezone.localdate(), created_by=actor,
                currency=currency or (method.account.currency if method.account_id else "XAF"))
    validate_payment(p)
    assign_number(p, module=M, setting="numbering.payment_pattern", name="payment", on=p.date)
    p.save()
    audit.log(actor=actor, action="create", obj=p)
    for a in allocations or []:
        allocate(payment=p, actor=actor, source=a["source"], source_ref=str(a["source_ref"]), amount=a["amount"],
                 label=a.get("label", ""))
    return p


def allocate(*, payment: Payment, actor, source: str, source_ref: str, amount, label: str = "") -> PaymentAllocation:
    """F03 — settle one more document with this payment (RG08)."""
    p = Payment.objects.select_for_update().get(pk=payment.pk)
    ensure_perm(actor, f"{M}.change_payment", entity_id=p.entity_id)
    require(p.status in (Payment.Status.PENDING, Payment.Status.CONFIRMED), "RG08",
            _("Only a pending or confirmed payment can be allocated."))
    require(bool(source.strip()) and bool(str(source_ref).strip()), "RG08", _("Name the document settled."), "source")
    try:
        amount = Decimal(str(amount)).quantize(CENT)
    except ArithmeticError:
        require(False, "RG08", _("Enter an amount."), "amount")
    require(amount > 0, "RG08", _("Enter a positive amount."), "amount")
    current = p.allocations.exclude(source=source, source_ref=source_ref)
    require(sum((a.amount for a in current), Decimal("0")) + amount <= p.amount, "RG08",
            _("The allocations exceed the payment amount."), "amount")
    a, _created = PaymentAllocation.objects.update_or_create(
        payment=p, source=source.strip(), source_ref=str(source_ref).strip(),
        defaults={"entity_id": p.entity_id, "amount": amount, "label": label, "updated_by": actor,
                  "created_by": actor})
    audit.log(actor=actor, action="allocate", obj=p, data={"document": f"{source}:{source_ref}", "amount": str(amount)})
    return a


def allocate_action(p: Payment, actor, data: dict) -> Payment:
    allocate(payment=p, actor=actor, source=str(data.get("source", "")), source_ref=str(data.get("source_ref", "")),
             amount=data.get("amount") or 0, label=str(data.get("label", "")))
    return p


def unallocate_action(p: Payment, actor, data: dict) -> Payment:
    ensure_perm(actor, f"{M}.change_payment", entity_id=p.entity_id)
    require(p.status in (Payment.Status.PENDING, Payment.Status.CONFIRMED), "RG08",
            _("Only a pending or confirmed payment can be allocated."))
    p.allocations.filter(pk=data.get("allocation_id")).delete()
    return p


def confirm_payment(*, payment: Payment, actor, reference: str = "") -> Payment:
    """F02 — confirmation (cashier, or operator callback); emits payments.payment.confirmed."""
    from .workflows import payment_flow
    return payment_flow.run(payment, "confirm", actor=actor, data={"reference": reference})


def void_payment(*, payment: Payment, actor, reason: str) -> Payment:
    """F07 — RG10."""
    from .workflows import payment_flow
    return payment_flow.run(payment, "void", actor=actor, data={"reason": reason})


def receipt_pdf(*, payment: Payment, actor) -> bytes:
    """F08 — receipt of a payment received (letter of module 121)."""
    from modules.documents.services import render_pdf
    ensure_perm(actor, f"{M}.view_payment", entity_id=payment.entity_id)
    require(payment.direction == Payment.Direction.IN and bool(payment.receipt_number), "RG09",
            _("Only a confirmed payment received has a receipt."))
    amount = f"{payment.amount:,.0f}".replace(",", " ")
    lines = [_("Receipt no. %(n)s") % {"n": payment.receipt_number}, "",
             _("Received from: %(who)s") % {"who": str(payment.party) if payment.party_id else "—"},
             _("Amount: %(amount)s %(cur)s") % {"amount": amount, "cur": payment.currency},
             _("Method: %(m)s") % {"m": str(payment.method)},
             _("Date: %(d)s") % {"d": payment.date.strftime("%d/%m/%Y")}]
    if payment.reference:
        lines.append(_("Operator reference: %(r)s") % {"r": payment.reference})
    if payment.label:
        lines.append(_("Purpose: %(l)s") % {"l": payment.label})
    for a in payment.allocations.all():
        lines.append(f"  • {a}: {a.amount:,.0f}".replace(",", " "))
    if payment.status == Payment.Status.VOIDED:
        lines += ["", _("VOIDED: %(r)s") % {"r": payment.status_reason}]
    elif payment.refunded_amount:
        lines += ["", _("Refunded: %(a)s") % {"a": f"{payment.refunded_amount:,.0f}".replace(",", " ")}]
    lines += ["", _("Payment number %(n)s") % {"n": payment.number}]
    audit.log(actor=actor, action="receipt_printed", obj=payment)
    return render_pdf(entity_id=payment.entity_id, body="\n".join(lines),
                      title=_("Receipt %(n)s") % {"n": payment.receipt_number})


# ── Batches (F06) ─────────────────────────────────────────────────────────────────────────────

def batch_add_action(b: PaymentBatch, actor, data: dict) -> PaymentBatch:
    """Put pending payments in a draft batch."""
    ensure_perm(actor, f"{M}.change_paymentbatch", entity_id=b.entity_id)
    require(b.status == PaymentBatch.Status.DRAFT, "F06", _("The batch is no longer a draft."))
    ids = data.get("payment_ids") or []
    qs = Payment.objects.filter(entity_id=b.entity_id, pk__in=ids, status=Payment.Status.PENDING)
    require(qs.count() == len(set(ids)), "F06", _("Only pending payments of this entity can be added."))
    qs.update(batch=b)
    return b


def batch_remove_action(b: PaymentBatch, actor, data: dict) -> PaymentBatch:
    ensure_perm(actor, f"{M}.change_paymentbatch", entity_id=b.entity_id)
    require(b.status == PaymentBatch.Status.DRAFT, "F06", _("The batch is no longer a draft."))
    b.payments.filter(pk=data.get("payment_id")).update(batch=None)
    return b


def guard_batch_confirm(b: PaymentBatch, actor, data: dict) -> None:
    require(b.payments.exists(), "F06", _("The batch is empty."))


def effect_batch_confirm(b: PaymentBatch, actor, data: dict) -> None:
    """Every pending payment of the batch is confirmed; one failure cancels the whole confirmation."""
    for p in b.payments.filter(status=Payment.Status.PENDING):
        confirm_payment(payment=p, actor=actor)


def effect_batch_cancel(b: PaymentBatch, actor, data: dict) -> None:
    b.payments.filter(status=Payment.Status.PENDING).update(batch=None)


@transaction.atomic
def refund_payment(*, payment: Payment, amount: Decimal, reason: str, actor) -> Refund:
    """F04 — RG06 refund ≤ amount not yet refunded; full refund closes the payment."""
    p = Payment.objects.select_for_update().get(pk=payment.pk)
    ensure_perm(actor, f"{M}.refund_payment", entity_id=p.entity_id)
    amount = Decimal(str(amount))
    require(p.status == Payment.Status.CONFIRMED, "RG06", _("Only a confirmed payment can be refunded."))
    require(Decimal("0") < amount <= p.refundable, "RG06", _("The refund exceeds the refundable amount."), "amount")
    require(bool((reason or "").strip()), "RG06", _("A reason is required."), "reason")
    r = Refund.objects.create(entity_id=p.entity_id, payment=p, amount=amount, reason=reason,
                              date=timezone.localdate(), created_by=actor)
    sign = -1 if p.direction == "in" else 1
    r.movement_ref = _movement(p, sign * amount, _("Refund %(n)s") % {"n": p.number}, f"refund-{r.pk}")
    r.save(update_fields=["movement_ref"])
    p.refunded_amount += amount
    if p.refundable == 0:
        p.status = Payment.Status.REFUNDED
    p.save(update_fields=["refunded_amount", "status"])
    audit.log(actor=actor, action="refund", obj=p, data={"amount": str(amount)})
    emit("payments.payment.refunded", payload(p, actor, amount=str(amount), source=p.source,
                                              source_ref=p.source_ref))
    return r


def refund_action(p: Payment, actor, data: dict) -> Payment:
    refund_payment(payment=p, amount=Decimal(str(data.get("amount") or p.refundable)),
                   reason=data.get("reason", ""), actor=actor)
    return p


def payments_for(*, entity_id: int, source: str, source_ref: str) -> dict:
    """F05 — what a business object received: payments made for it (confirmed minus refunded) and its share of
    payments that settle several documents (allocations)."""
    ref = str(source_ref)
    done = ["confirmed", "refunded"]
    direct = Payment.objects.filter(entity_id=entity_id, source=source, source_ref=ref, status__in=done,
                                    allocations__isnull=True)
    paid = sum((p.amount - p.refunded_amount for p in direct), Decimal("0"))
    shares = PaymentAllocation.objects.filter(entity_id=entity_id, source=source, source_ref=ref,
                                              payment__status__in=done)
    paid += sum((a.amount for a in shares), Decimal("0"))
    pending = (Payment.objects.filter(entity_id=entity_id, status="pending")
               .filter(Q(source=source, source_ref=ref) | Q(allocations__source=source, allocations__source_ref=ref))
               .distinct().count())
    return {"paid": paid, "count": direct.count() + shares.count(), "pending": pending}
