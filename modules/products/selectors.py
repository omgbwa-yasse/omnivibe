"""Reads of module 120."""
from __future__ import annotations

from django.db.models import Q, QuerySet

from omni.core.permissions import filter_queryset, has_perm

from . import permissions as perms
from .models import Product


def visible_products(user) -> QuerySet[Product]:
    return filter_queryset(Product.objects.select_related("unit", "category"), user, perms.VIEW)


def filter_products(qs: QuerySet[Product], params) -> QuerySet[Product]:
    q = (params.get("q") or "").strip()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(code__icontains=q) | Q(barcode=q))
    if starts := (params.get("starts") or "").strip()[:1]:
        qs = qs.filter(name__istartswith=starts)
    if params.get("kind") in Product.Kind.values:
        qs = qs.filter(kind=params["kind"])
    if params.get("category"):
        qs = qs.filter(category_id=params["category"])
    if params.get("entity"):
        qs = qs.filter(entity_id=params["entity"])
    state = params.get("state", "active")
    if state == "active":
        qs = qs.filter(archived_at__isnull=True)
    elif state == "archived":
        qs = qs.filter(archived_at__isnull=False)
    return qs


def can_see_purchase(user, product: Product) -> bool:
    return has_perm(user, perms.VIEW_PURCHASE, entity_id=product.entity_id)


def allowed_actions(user, product: Product) -> list[str]:
    out = []
    if product.is_active:
        if has_perm(user, perms.CHANGE, entity_id=product.entity_id):
            out.append("update")
        if has_perm(user, perms.ARCHIVE, entity_id=product.entity_id):
            out.append("archive")
    elif has_perm(user, perms.ARCHIVE, entity_id=product.entity_id):
        out.append("restore")
    return out
