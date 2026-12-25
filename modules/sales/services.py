"""Sales services (module 17). Public interface used by the sector modules:

    create_invoice(entity=, lines=[{label, quantity, unit_price, product?, tax_rate?, discount_percent?}],
                   customer=None, origin="", post=True, actor=None) -> SalesDocument
    register_payment(doc, amount=, method=, actor=)
    credit_note(invoice, lines=None, reason="")

RG01 a document is posted with at least one line; RG02 posted documents are locked (totals frozen);
RG03 a payment never exceeds the balance; RG04 a credit note never exceeds the invoice total;
RG05 a paid or partially paid invoice cannot be cancelled (issue a credit note).
"""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from omni.core.settings import get_setting
from omni.sector import ZERO, D, RuleError, assign_number, cents, emit, transition

from .models import Payment, SalesDocument, SalesLine

S = SalesDocument.State
PATTERN = {"invoice": "numbering.invoice_pattern", "quote": "numbering.quote_pattern",
           "order": "numbering.quote_pattern", "credit_note": "numbering.invoice_pattern"}


def _compute(doc: SalesDocument) -> None:
    untaxed = tax = ZERO
    for line in doc.lines.all():
        base = cents(D(line.quantity) * D(line.unit_price) * (1 - D(line.discount_percent) / 100))
        if line.subtotal != base:
            line.subtotal = base
            line.save(update_fields=["subtotal"])
        untaxed += base
        tax += cents(base * D(line.tax_rate) / 100)
    doc.untaxed, doc.tax, doc.total = untaxed, tax, untaxed + tax


@transaction.atomic
def create_document(*, entity, kind: str = "invoice", lines: list[dict], customer=None, origin: str = "",
                    date: dt.date | None = None, currency: str | None = None, post: bool = False,
                    actor=None, source: SalesDocument | None = None, notes: str = "") -> SalesDocument:
    doc = SalesDocument.objects.create(
        entity=entity, kind=kind, customer=customer, origin=origin, source=source, notes=notes,
        date=date or timezone.localdate(), currency=currency or entity.currency, created_by=actor)
    for spec in lines:
        product = spec.get("product")
        SalesLine.objects.create(
            entity=entity, document=doc, product=product,
            label=spec.get("label") or (product.name if product else "—"),
            quantity=D(spec.get("quantity", 1)),
            unit_price=D(spec["unit_price"] if "unit_price" in spec else (product.sale_price if product else 0)),
            discount_percent=D(spec.get("discount_percent", 0)), tax_rate=D(spec.get("tax_rate", 0)))
    _compute(doc)
    doc.save()
    if post:
        post_document(doc, actor=actor)
    return doc


def create_invoice(**kw) -> SalesDocument:
    kw.setdefault("post", True)
    return create_document(kind="invoice", **kw)


@transaction.atomic
def post_document(doc: SalesDocument, *, actor=None) -> SalesDocument:
    if not doc.lines.exists():
        raise RuleError("RG01", "Un document sans ligne ne peut pas être validé.")
    transition(doc, S.POSTED, allowed={S.DRAFT}, action="post")
    _compute(doc)
    assign_number(doc, name=f"sales.{doc.kind}",
                  pattern=get_setting("sales", PATTERN[doc.kind], entity=doc.entity), on=doc.date)
    if doc.kind == "invoice" and not doc.due_date:
        doc.due_date = doc.date + dt.timedelta(days=int(get_setting("sales", "invoice.payment_days",
                                                                    entity=doc.entity)))
    if doc.total == ZERO and doc.kind == "invoice":
        doc.state = S.PAID
    doc.save()
    emit("credit_note.posted" if doc.kind == "credit_note" else "invoice.posted", doc, total=str(doc.total))
    return doc


@transaction.atomic
def accept_quote(doc: SalesDocument, *, actor=None, invoice: bool = True) -> SalesDocument:
    if doc.kind != "quote":
        raise RuleError("RG06", "Seul un devis peut être accepté.")
    transition(doc, S.ACCEPTED, allowed={S.DRAFT, S.POSTED}, action="accept")
    if not doc.number:
        assign_number(doc, name="sales.quote", pattern=get_setting("sales", PATTERN["quote"], entity=doc.entity))
    doc.save()
    emit("quote.accepted", doc)
    if invoice:
        return create_invoice(entity=doc.entity, customer=doc.customer, origin=f"quote:{doc.number}", source=doc,
                              actor=actor, lines=[{"product": ln.product, "label": ln.label, "quantity": ln.quantity,
                                                   "unit_price": ln.unit_price, "tax_rate": ln.tax_rate,
                                                   "discount_percent": ln.discount_percent}
                                                  for ln in doc.lines.all()])
    return doc


@transaction.atomic
def register_payment(doc: SalesDocument, *, amount, method: str = "cash", reference: str = "",
                     actor=None, date: dt.date | None = None) -> SalesDocument:
    amount = D(amount)
    if doc.kind != "invoice" or doc.state not in (S.POSTED, S.PARTIAL):
        raise RuleError("RG03", "Seule une facture validée non soldée peut être encaissée.")
    if amount <= ZERO or amount > doc.balance:
        raise RuleError("RG03", f"Le montant doit être compris entre 0 et le solde ({doc.balance}).", "amount")
    Payment.objects.create(entity=doc.entity, document=doc, amount=amount, method=method, reference=reference,
                           date=date or timezone.localdate(), created_by=actor)
    doc.paid += amount
    doc.state = S.PAID if doc.paid >= doc.total else S.PARTIAL
    doc.save(update_fields=["paid", "state", "updated_at"])
    if doc.state == S.PAID:
        emit("invoice.paid", doc)
    return doc


@transaction.atomic
def credit_note(invoice: SalesDocument, *, amount=None, reason: str = "", actor=None) -> SalesDocument:
    if invoice.kind != "invoice" or invoice.state in (S.DRAFT, S.CANCELLED):
        raise RuleError("RG04", "Un avoir porte sur une facture validée.")
    already = sum((c.total for c in invoice.derived.filter(kind="credit_note").exclude(state=S.CANCELLED)), ZERO)
    amount = D(amount) if amount is not None else invoice.total - already
    if amount <= ZERO or amount + already > invoice.total:
        raise RuleError("RG04", "L'avoir dépasse le montant restant de la facture.", "amount")
    return create_document(entity=invoice.entity, kind="credit_note", customer=invoice.customer, source=invoice,
                           origin=f"invoice:{invoice.number}", notes=reason, actor=actor, post=True,
                           lines=[{"label": reason or f"Avoir sur {invoice.number}", "unit_price": amount}])


@transaction.atomic
def cancel(doc: SalesDocument, *, actor=None) -> SalesDocument:
    if doc.paid > ZERO:
        raise RuleError("RG05", "Document déjà encaissé : émettez un avoir.")
    was = doc.state
    transition(doc, S.CANCELLED, allowed={S.DRAFT, S.POSTED, S.ACCEPTED}, action="cancel")
    doc.save(update_fields=["state", "updated_at"])
    if was == S.POSTED and doc.kind in ("invoice", "credit_note"):
        emit("invoice.cancelled", doc, kind=doc.kind)   # stock and accounting links undo what they recorded
    return doc


def outstanding(entity, customer=None) -> Decimal:
    qs = SalesDocument.objects.filter(entity=entity, kind="invoice", state__in=[S.POSTED, S.PARTIAL])
    if customer is not None:
        qs = qs.filter(customer=customer)
    return sum((d.balance for d in qs), ZERO)
