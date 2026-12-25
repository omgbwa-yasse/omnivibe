"""Add-on maintenance_stock: RG01 a part is linked to an article (explicit link, else same code with P01);
RG02 at completion each part used leaves the stock once (consumption move); RG03 failure traced, retried."""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import transaction

from modules.maintenance.models import PartUsage, SparePart, WorkOrder
from modules.products.models import Product
from modules.stock import services as stock
from omni.core.activation import is_enabled
from omni.core.models import Entity
from omni.core.settings import get_setting

from .models import Issue, PartLink

NAME = "maintenance_stock"


def product_for(part: SparePart):
    link = PartLink.objects.filter(part=part).select_related("product").first()
    if link:
        return link.product
    if get_setting(NAME, "match_by_code", entity=part.entity_id) in (False, "false", "0"):
        return None
    return Product.objects.filter(entity_id=part.entity_id, code=part.code).first()


def issue(usage: PartUsage) -> Issue:
    rec, _ = Issue.objects.get_or_create(usage=usage, defaults={"entity_id": usage.entity_id, "state": "blocked"})
    if rec.state == "issued":
        return rec
    product = product_for(usage.part)
    if product is None:
        rec.state, rec.error = "blocked", f"Pièce {usage.part.code} non reliée à un article du stock"
    else:
        try:
            with transaction.atomic():
                rec.move = stock.move(
                    entity=Entity.objects.get(pk=usage.entity_id),
                    product=product,
                    quantity=usage.quantity,
                    kind="consumption",
                    reference=usage.work_order.number,
                    reason=f"OT {usage.work_order.number}",
                )
            rec.state, rec.error = "issued", ""
        except ValidationError as e:
            rec.state, rec.error = "blocked", "; ".join(e.messages)[:255]
    rec.save()
    return rec


def on_completed(event: str, payload: dict) -> None:
    eid = payload.get("entity_id")
    if not eid or not is_enabled(NAME, eid):
        return
    wo = WorkOrder.objects.filter(pk=payload.get("work_order_id")).first()
    if wo is None:
        return
    for usage in wo.part_usages.select_related("part", "work_order").filter(stock_issue__isnull=True):
        issue(usage)


def retry(entity_id: int) -> int:
    done = 0
    for rec in Issue.objects.filter(entity_id=entity_id, state="blocked").select_related(
        "usage__part", "usage__work_order"
    ):
        done += issue(rec.usage).state == "issued"
    return done


def link(part: SparePart, product_id) -> PartLink | None:
    if not product_id:
        PartLink.objects.filter(part=part).delete()
        return None
    product = Product.objects.filter(pk=product_id, entity_id=part.entity_id).first()
    if product is None:
        raise ValidationError({"product": ["Article inconnu."]})
    return PartLink.objects.update_or_create(part=part, defaults={"product": product})[0]


def board(entity_id: int) -> dict:
    parts = []
    for p in SparePart.objects.filter(entity_id=entity_id, is_active=True):
        prod = product_for(p)
        parts.append(
            {
                "id": str(p.pk),
                "code": p.code,
                "name": p.name,
                "product": {"id": str(prod.pk), "name": str(prod)} if prod else None,
                "explicit": PartLink.objects.filter(part=p).exists(),
                "available": str(stock.available(prod)) if prod else "",
            }
        )
    issues = [
        {
            "id": i.pk,
            "work_order": i.usage.work_order.number,
            "work_order_id": str(i.usage.work_order_id),
            "part": str(i.usage.part),
            "quantity": format(i.usage.quantity.normalize(), "f"),
            "state": i.state,
            "error": i.error,
        }
        for i in Issue.objects.filter(entity_id=entity_id).select_related("usage__part", "usage__work_order")[:100]
    ]
    products = [
        {"id": str(p.pk), "name": str(p)} for p in Product.objects.filter(entity_id=entity_id, kind="product")[:500]
    ]
    return {
        "parts": parts,
        "issues": issues,
        "products": products,
        "blocked": sum(1 for i in issues if i["state"] == "blocked"),
    }
