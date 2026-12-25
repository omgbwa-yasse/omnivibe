"""Offline point of sale: snapshot of the registers and the catalogue, and the three operations the till
records without network (open, sale, close). Each operation goes through the services of module 20.

The price the customer paid is the one shown on the till: it is kept even if the price changed on the server
in the meantime, and the answer says so (price_changed) so that the manager sees it.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError

from addons.offline.services import OfflineApp
from addons.offline.services import register as register_app
from modules.contacts.models.contact import Contact
from modules.pos import services as pos
from modules.pos.models import PosOrder, PosRegister
from modules.products.models import Product
from modules.stock import services as stock
from omni.core.models import Entity
from omni.sector import RuleError

METHODS = [("cash", "Espèces"), ("mobile", "Mobile money"), ("card", "Carte"), ("credit", "Crédit client")]


def _dec(v, field: str) -> Decimal:
    try:
        return Decimal(str(v))
    except (InvalidOperation, TypeError):
        raise ValidationError({field: "Montant invalide."}) from None


def _register(entity_id: int, rid) -> PosRegister:
    r = PosRegister.objects.filter(entity_id=entity_id, pk=rid, is_active=True).first()
    if r is None:
        raise ValidationError({"register": "Caisse inconnue ou fermée."})
    return r


def _session(r: PosRegister):
    s = r.sessions.filter(state="open").first()
    if s is None:
        raise RuleError("RG01", f"Aucune session ouverte sur la caisse {r.name}.")
    return s


def snapshot(user, entity_id: int) -> dict:
    entity = Entity.objects.get(pk=entity_id)
    registers = []
    for r in PosRegister.objects.filter(entity_id=entity_id, is_active=True).select_related("warehouse"):
        s = r.sessions.filter(state="open").first()
        registers.append({"id": r.pk, "name": r.name, "warehouse": r.warehouse.name if r.warehouse else "",
                          "session": {"id": s.pk, "opened_at": s.opened_at.isoformat(),
                                      "opening_cash": str(s.opening_cash),
                                      "expected_cash": str(pos.cash_expected(s))} if s else None})
    products = []
    for p in Product.objects.filter(entity_id=entity_id, archived_at__isnull=True).select_related("category"):
        products.append({"id": p.pk, "code": p.code, "name": p.name, "price": str(p.sale_price),
                         "barcode": p.barcode, "kind": p.kind,
                         "category": str(p.category) if p.category else "",
                         "stock": str(stock.available(p)) if p.kind == "product" else None})
    customers = [{"id": c.pk, "name": str(c), "phone": c.phone or ""}
                 for c in Contact.objects.filter(entity_id=entity_id).order_by("-pk")[:300]]
    return {"entity_name": entity.name, "currency": entity.currency, "registers": registers,
            "products": products, "customers": customers,
            "methods": [{"id": k, "label": v} for k, v in METHODS]}


def op_open(user, entity_id: int, data: dict, at) -> dict:
    r = _register(entity_id, data.get("register"))
    s = pos.open_session(r, opening_cash=_dec(data.get("opening_cash", 0), "opening_cash"), actor=user)
    return {"session": s.pk}


def op_sale(user, entity_id: int, data: dict, at) -> dict:
    r = _register(entity_id, data.get("register"))
    session = _session(r)
    lines, changed = [], []
    for raw in data.get("lines") or []:
        product = Product.objects.filter(entity_id=entity_id, pk=raw.get("product")).first()
        if product is None:
            raise ValidationError({"lines": "Produit inconnu."})
        price = _dec(raw.get("unit_price", product.sale_price), "unit_price")
        if price != product.sale_price:
            changed.append(product.name)
        lines.append({"product": product, "quantity": _dec(raw.get("quantity", 1), "quantity"),
                      "unit_price": price, "discount_percent": _dec(raw.get("discount_percent", 0), "discount")})
    payments = [{"method": p.get("method", "cash"), "amount": _dec(p.get("amount"), "amount")}
                for p in data.get("payments") or []]
    customer = None
    if data.get("customer"):
        customer = Contact.objects.filter(entity_id=entity_id, pk=data["customer"]).first()
    local = str(data.get("local_number") or "")[:60]
    order = pos.checkout(session, lines=lines, payments=payments, customer=customer, actor=user,
                         origin=f"offline:{local}" if local else "offline")
    return {"order": order.pk, "number": order.number, "total": str(order.total), "change": str(order.change),
            "local_number": local, "price_changed": changed}


def op_close(user, entity_id: int, data: dict, at) -> dict:
    r = _register(entity_id, data.get("register"))
    s = pos.close_session(_session(r), counted_cash=_dec(data.get("counted_cash"), "counted_cash"),
                          reason=str(data.get("reason") or ""), actor=user)
    return {"session": s.pk, "expected_cash": str(s.expected_cash), "difference": str(s.difference)}


def offline_tickets(entity_id: int):
    return PosOrder.objects.filter(entity_id=entity_id, origin__startswith="offline")


def register() -> None:
    register_app(OfflineApp(name="pos", perm="pos.operate", snapshot=snapshot,
                            handlers={"open": op_open, "sale": op_sale, "close": op_close}))
