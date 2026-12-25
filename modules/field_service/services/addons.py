"""Add-ons of module 77, run on `field_service.intervention_closed` (docs/01-cadrage.md §6):

- field_service_stock (P07): parts linked to a product leave the stock (module 19) as a consumption;
- field_service_billing (P08): the validated, billable intervention is invoiced (module 17): labour at the
  type's hourly rate, parts at the product's sale price (else their cost).
Each runs once per intervention and part (flags), never blocks the validation, and is logged."""
from __future__ import annotations

import logging
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils.translation import gettext as _

from omni.core.settings import get_setting

from ..models import Intervention, InterventionPart
from ._common import log

logger = logging.getLogger("omni.field_service")


def _on(entity_id: int, key: str) -> bool:
    return bool(get_setting("field_service", key, entity=entity_id))


@transaction.atomic
def consume_parts(i: Intervention, actor) -> int:
    from omni.vertical import stock_move
    n = 0
    for p in InterventionPart.objects.select_for_update().filter(intervention=i, product__isnull=False,
                                                                 stock_moved=False).select_related("product"):
        stock_move(entity_id=i.entity_id, product=p.product, quantity=p.quantity, kind="consumption",
                   reference=f"field_service:{i.number}", actor=actor)
        p.stock_moved = True
        p.save(update_fields=["stock_moved", "updated_at"])
        n += 1
    if n:
        log(i, actor, "field_service.parts_consumed", parts=n)
    return n


def billing_lines(i: Intervention) -> list[dict]:
    lines = []
    rate = i.type.hourly_rate or Decimal(0)
    hours = (Decimal(i.work_minutes or 0) / 60).quantize(Decimal("0.01"))
    if hours > 0 and rate > 0:
        lines.append({"label": _("Labour — %(t)s %(n)s") % {"t": i.type.label(), "n": i.number},
                      "quantity": hours, "unit_price": rate})
    for p in i.parts.select_related("product"):
        price = p.product.sale_price if p.product_id and p.product.sale_price else (p.unit_cost or Decimal(0))
        if price > 0:
            lines.append({"label": p.label, "quantity": p.quantity, "unit_price": price,
                          **({"product": p.product} if p.product_id else {})})
    return lines


@transaction.atomic
def invoice(i: Intervention, actor) -> str:
    """Invoice once; returns the invoice number ('' when there is nothing to bill)."""
    from omni.vertical import bill
    i = Intervention.objects.select_for_update().select_related("type", "customer").get(pk=i.pk)
    if i.invoice_ref or not i.billable or i.status != Intervention.Status.CLOSED:
        return i.invoice_ref
    lines = billing_lines(i)
    if not lines:
        return ""
    inv = bill(entity_id=i.entity_id, customer=i.customer, lines=lines, origin=f"field_service:{i.number}",
               actor=actor)
    i.invoice_ref = inv.number or str(inv.pk)
    i.save(update_fields=["invoice_ref", "updated_at"])
    log(i, actor, "field_service.invoiced", invoice=i.invoice_ref)
    return i.invoice_ref


def on_closed(_event: str, payload: dict) -> None:
    i = Intervention.objects.filter(pk=payload.get("id")).select_related("type").first()
    if i is None:
        return
    actor = get_user_model().objects.filter(pk=payload.get("actor_id")).first()
    for key, fn in (("stock.consume_parts", consume_parts), ("billing.enabled", invoice)):
        if _on(i.entity_id, key):
            try:
                fn(i, actor)
            except Exception:  # noqa: BLE001 — never undoes the validation; visible as "not invoiced / not moved"
                logger.warning("field_service %s: %s failed for %s", key, fn.__name__, i.number, exc_info=True)
