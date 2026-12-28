"""Insurance claims (garage).

RG01 — one claim per repair order, with the insurer (a company contact) and the policy number; numbered SIN-YYYY-NNNN.
RG02 — circuit: declared → assessed (expert, date, amount) → agreed (amount ≤ assessed) or refused (reason).
RG03 — the insurer's share = agreed amount − deductible (never below 0). The garage invoices the whole repair to the
       customer as usual (module garage, at delivery); then the claim is settled: a credit note of the insurer's
       share on the customer's invoice and an invoice of that share to the insurer (module sales), so the customer
       pays only the deductible and what the insurer does not cover.
RG04 — settlement runs by itself at delivery (garage.order.delivered) for an agreed claim, or with `settle`.
"""
from __future__ import annotations

from decimal import Decimal

from django.db.models.signals import pre_save
from django.dispatch import receiver

from omni.sector import RuleError, assign_number, emit, transition

from .models import Claim

C = Claim.State


@receiver(pre_save, sender=Claim)
def _check(sender, instance: Claim, **_):
    c = instance
    c.entity_id = c.order.entity_id
    if c.insurer.entity_id != c.entity_id or c.insurer.kind != "company":
        raise RuleError("RG01", "The insurer is a company contact of the entity.", "insurer")
    if c.deductible < 0:
        raise RuleError("RG03", "The deductible is not negative.", "deductible")
    if not c.pk:
        assign_number(c, name="garage_insurance.claim", pattern="SIN-{YYYY}-{SEQ:4}")


def share(c: Claim) -> Decimal:
    return max(Decimal("0"), (c.agreed_amount or Decimal("0")) - c.deductible)


def assess(c: Claim, *, actor=None, expert: str = "", assessed_on=None, amount=None, **_):
    if not expert or not assessed_on or amount in (None, ""):
        raise RuleError("RG02", "Give the expert, the date and the amount assessed.")
    transition(c, C.ASSESSED, allowed=(C.DECLARED,), action="assess")
    c.expert, c.assessed_on, c.assessed_amount = expert[:200], assessed_on, Decimal(str(amount))
    c.save()
    return c


def agree(c: Claim, *, actor=None, amount=None, reference: str = "", **_):
    amount = Decimal(str(amount if amount not in (None, "") else c.assessed_amount or 0))
    if amount <= 0 or (c.assessed_amount is not None and amount > c.assessed_amount):
        raise RuleError("RG02", "The agreed amount is positive and at most the amount assessed.", "amount")
    transition(c, C.AGREED, allowed=(C.ASSESSED,), action="agree")
    c.agreed_amount = amount
    c.claim_reference = reference[:60] or c.claim_reference
    c.save()
    return c


def refuse(c: Claim, *, actor=None, reason: str = "", **_):
    if not reason.strip():
        raise RuleError("RG02", "Give the insurer's reason.", "reason")
    transition(c, C.REFUSED, allowed=(C.DECLARED, C.ASSESSED), action="refuse")
    c.refusal_reason = reason[:300]
    c.save()
    return c


def settle(c: Claim, *, actor=None, **_):
    from modules.sales.services import credit_note
    from omni.vertical import bill
    o = c.order
    if o.invoice_id is None:
        raise RuleError("RG03", "The repair order is not invoiced yet (deliver it first).")
    amount = share(c)
    transition(c, C.SETTLED, allowed=(C.AGREED,), action="settle")
    if amount > 0:
        c.customer_credit = credit_note(o.invoice, amount=min(amount, o.invoice.total), actor=actor,
                                        reason=f"Prise en charge assurance {c.insurer.name} — sinistre {c.number}")
        c.insurer_invoice = bill(entity_id=c.entity_id, customer=c.insurer, actor=actor,
                                 origin=f"garage_insurance.claim:{c.pk}",
                                 lines=[{"label": f"Sinistre {c.number} — police {c.policy_number} — {o.vehicle} — "
                                                  f"OR {o.number}"[:200], "quantity": 1, "unit_price": amount}])
    c.save()
    emit("garage_insurance.settled", c, amount=str(amount))
    return c


def cancel(c: Claim, *, actor=None, **_):
    transition(c, C.CANCELLED, allowed=(C.DECLARED, C.ASSESSED, C.AGREED), action="cancel")
    c.save()
    return c


def on_delivered(event: str, payload: dict) -> None:
    c = Claim.objects.filter(order_id=payload.get("id"), state=C.AGREED).first()
    if c is not None:
        try:
            settle(c)
        except RuleError:
            pass
