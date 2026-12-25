"""Module 20 Point de vente. Public interface used by shop, restaurant, bakery, cinema, park…:

    open_session(register, opening_cash=0, actor=None) -> PosSession
    checkout(session, lines=[{product?, label?, quantity, unit_price?, discount_percent?, stock?}],
             payments=[{method, amount}], customer=None, origin="", actor=None) -> PosOrder
    close_session(session, counted_cash=, actor=None) -> PosSession

RG01 a ticket needs an open session; RG02 payments cover the total, only cash gives change;
RG03 stocked products leave the register's warehouse (stock.move issue), unless the line says stock=False
(the caller already moved it, e.g. restaurant ingredients); RG04 each ticket becomes a paid sales invoice;
RG05 a session closes once, the difference counted − expected is recorded and must stay within P02 unless
a reason is given; RG06 "credit" payments need a customer and leave the invoice open for that amount.
"""
from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from modules.sales import services as sales
from modules.stock import services as stock
from omni.core.settings import get_setting
from omni.sector import ZERO, D, RuleError, assign_number, cents, emit, transition

from .models import PosOrder, PosOrderLine, PosPayment, PosRegister, PosSession


@transaction.atomic
def open_session(register: PosRegister, *, opening_cash=0, actor=None) -> PosSession:
    if register.sessions.filter(state="open").exists():
        raise RuleError("RG05", "Une session est déjà ouverte sur cette caisse.")
    s = PosSession.objects.create(entity=register.entity, register=register, opened_at=timezone.now(),
                                  opening_cash=D(opening_cash), created_by=actor)
    emit("pos.session_opened", s)
    return s


@transaction.atomic
def checkout(session: PosSession, *, lines: list[dict], payments: list[dict], customer=None, origin: str = "",
             actor=None) -> PosOrder:
    if session.state != "open":
        raise RuleError("RG01", "La session de caisse est fermée.")
    if not lines:
        raise RuleError("RG01", "Ticket vide.")
    order = PosOrder.objects.create(entity=session.entity, session=session, customer=customer, origin=origin,
                                    created_by=actor)
    total = ZERO
    for spec in lines:
        product = spec.get("product")
        price = D(spec["unit_price"]) if spec.get("unit_price") is not None else D(product.sale_price)
        line = PosOrderLine.objects.create(
            entity=session.entity, order=order, product=product, quantity=D(spec.get("quantity", 1)),
            label=spec.get("label") or (product.name if product else "—"), unit_price=price,
            discount_percent=D(spec.get("discount_percent", 0)))
        total += cents(line.quantity * price * (1 - line.discount_percent / 100))
        if product is not None and product.kind == "product" and spec.get("stock", True):
            stock.move(entity=session.entity, product=product, quantity=line.quantity, kind="issue",
                       source=session.register.warehouse, reference=f"pos:{order.pk}", actor=actor,
                       lot=spec.get("lot"))
    paid = sum((D(p["amount"]) for p in payments), ZERO)
    credit = sum((D(p["amount"]) for p in payments if p.get("method") == "credit"), ZERO)
    cash = sum((D(p["amount"]) for p in payments if p.get("method", "cash") == "cash"), ZERO)
    if credit and customer is None:
        raise RuleError("RG06", "Un paiement à crédit exige un client.")
    if paid < total:
        raise RuleError("RG02", f"Paiement insuffisant : {paid} pour {total}.", "payments")
    change = paid - total
    if change > cash:
        raise RuleError("RG02", "Seules les espèces peuvent donner lieu à un rendu de monnaie.", "payments")
    for p in payments:
        PosPayment.objects.create(entity=session.entity, order=order, method=p.get("method", "cash"),
                                  amount=D(p["amount"]))
    order.total, order.change = total, change
    assign_number(order, name="pos.ticket",
                  pattern=get_setting("pos", "numbering.ticket_pattern", entity=session.entity), reset="monthly")
    invoice = sales.create_invoice(
        entity=session.entity, customer=customer, origin=f"pos:{order.number}", actor=actor,
        lines=[{"product": ln.product, "label": ln.label, "quantity": ln.quantity, "unit_price": ln.unit_price,
                "discount_percent": ln.discount_percent} for ln in order.lines.all()])
    if total - credit > ZERO:
        sales.register_payment(invoice, amount=total - credit, method="pos", reference=order.number, actor=actor)
    order.invoice = invoice
    order.save()
    emit("pos.order_paid", order, total=str(total), origin=origin)
    return order


def cash_expected(session: PosSession):
    cash_in = sum((p.amount for p in PosPayment.objects.filter(order__session=session, method="cash")), ZERO)
    change = sum((o.change for o in session.orders.all()), ZERO)
    return session.opening_cash + cash_in - change


@transaction.atomic
def close_session(session: PosSession, *, counted_cash, reason: str = "", actor=None) -> PosSession:
    transition(session, "closed", allowed={"open"}, action="close")
    session.expected_cash = cash_expected(session)
    session.counted_cash = D(counted_cash)
    session.difference = session.counted_cash - session.expected_cash
    tolerance = D(get_setting("pos", "cash.max_difference", entity=session.entity))
    if abs(session.difference) > tolerance and not reason.strip():
        raise RuleError("RG05", f"Écart de caisse de {session.difference} : un motif est obligatoire.")
    session.closed_at = timezone.now()
    session.save()
    emit("pos.session_closed", session, difference=str(session.difference))
    return session


def session_report(session: PosSession) -> dict:
    by_method: dict[str, str] = {}
    for p in PosPayment.objects.filter(order__session=session):
        by_method[p.method] = str(D(by_method.get(p.method, 0)) + p.amount)
    return {"orders": session.orders.count(), "total": str(sum((o.total for o in session.orders.all()), ZERO)),
            "by_method": by_method, "expected_cash": str(cash_expected(session))}
