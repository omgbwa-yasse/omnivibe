"""Product variants.

RG01 — a model article lists its attributes; `generate` creates one article of module products per combination of
       the chosen values (all values of each attribute by default), through its own service `create_product`:
       code = model code + value codes (TSHIRT-M-ROUGE), name = model name + values, sale price = model price +
       extras of the values, same unit, category and purchase price. Existing combinations are left alone.
RG02 — a combination exists once per model; a variant article is never itself a model.
RG03 — `variants_of(product)` and `GET products_variants/matrix?product=` give the grid (values → article,
       code, price) for the sales screens.
"""
from __future__ import annotations

import itertools
from decimal import Decimal

from django.http import JsonResponse

from omni.sector import RuleError, emit

from .models import Template, Variant


def generate(t: Template, *, actor=None, value_ids: list | None = None, **_) -> Template:
    from modules.products.services import create_product
    if Variant.objects.filter(product=t.product).exists():
        raise RuleError("RG02", "A variant cannot be a model.")
    attrs = list(t.attributes.order_by("name"))
    if not attrs:
        raise RuleError("RG01", "Choose at least one attribute.", "attributes")
    chosen = set(int(v) for v in value_ids or [])
    axes = []
    for a in attrs:
        vals = [v for v in a.values.all() if not chosen or v.pk in chosen]
        if not vals:
            raise RuleError("RG01", f"No value chosen for « {a.name} ».")
        axes.append(vals)
    base, n = t.product, 0
    for combo in itertools.product(*axes):
        key = "-".join(v.code.upper() for v in combo)
        if Variant.objects.filter(template=t, key=key).exists():
            continue
        p = create_product(actor=actor, entity_id=base.entity_id, name=f"{base.name} {' '.join(v.name for v in combo)}"[:200],
                           code=f"{base.code}-{key}"[:40], description=base.description, kind=base.kind,
                           category_id=base.category_id, unit_id=base.unit_id, currency=base.currency,
                           purchase_price=base.purchase_price,
                           sale_price=base.sale_price + sum((v.price_extra for v in combo), Decimal(0)))
        var = Variant.objects.create(entity_id=base.entity_id, template=t, product=p, key=key, created_by=actor)
        var.values.set(combo)
        n += 1
    emit("products_variants.generated", t, product=base.code, created=n)
    return t


def variants_of(product) -> list[dict]:
    t = Template.objects.filter(product=product).first()
    if t is None:
        return []
    return [{"product": str(v.product_id), "code": v.product.code, "name": v.product.name,
             "price": str(v.product.sale_price), "values": {x.attribute.code: x.name for x in v.values.all()}}
            for v in t.variants.select_related("product").prefetch_related("values__attribute")]


def matrix_view(request):
    from omni.api import _auth
    from omni.core.permissions import has_perm
    if denied := _auth(request):
        return denied
    from modules.products.models import Product
    p = Product.objects.filter(pk=request.GET.get("product")).first()
    if p is None or not has_perm(request.user, "products_variants.view", entity_id=p.entity_id):
        return JsonResponse({"detail": "not found"}, status=404)
    return JsonResponse({"results": variants_of(p)})



