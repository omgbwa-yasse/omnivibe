"""Add-on stock_barcode — RG01 EAN-13 check digit (GS1); RG02 internal codes = P01 prefix + 9 digits, unique in the
entity, given only to stocked products without a barcode; RG03 a scan finds the product by barcode, else by its
code; RG04 receipt and issue go through stock.move (stock rules apply: no negative stock), a count adjusts the
quantity to what was counted; every operation carries the reference « scan »."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q

from modules.products.models import Product
from modules.stock import services as stock
from modules.stock.models import Warehouse
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting

NAME = "stock_barcode"
KINDS = {"receipt": "Entrée", "issue": "Sortie", "count": "Comptage"}


def check_digit(digits12: str) -> str:
    """RG01 — GS1 mod 10: weights 1 and 3 from the left on 12 digits."""
    total = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(digits12))
    return str((10 - total % 10) % 10)


def is_ean13(code: str) -> bool:
    return len(code) == 13 and code.isdigit() and check_digit(code[:12]) == code[12]


@transaction.atomic
def assign_codes(*, actor, entity, product_ids=None) -> list[dict]:
    """RG02 — internal EAN-13 for stocked products that have no barcode."""
    ensure_perm(actor, "products.change_product", entity_id=entity.pk)
    prefix = str(get_setting(NAME, "prefix", entity=entity.pk) or "200")
    if not (len(prefix) == 3 and prefix.isdigit() and 200 <= int(prefix) <= 299):
        raise ValidationError({"prefix": ["Le préfixe doit être compris entre 200 et 299."]})
    qs = Product.objects.select_for_update().filter(entity=entity, kind="product", barcode="")
    if product_ids:
        qs = qs.filter(pk__in=product_ids)
    used = set(Product.objects.filter(entity=entity, barcode__startswith=prefix).values_list("barcode", flat=True))
    n, out = 0, []
    for p in qs.order_by("pk"):
        while True:
            n += 1
            body = f"{prefix}{n:09d}"
            code = body + check_digit(body)
            if code not in used:
                break
        p.barcode = code
        p.save(update_fields=["barcode"])
        used.add(code)
        out.append({"id": str(p.pk), "name": p.name, "barcode": code})
    return out


def find(entity, code: str) -> Product | None:
    """RG03."""
    code = (code or "").strip()
    if not code:
        return None
    return (Product.objects.filter(entity=entity, barcode=code).first()
            or Product.objects.filter(entity=entity, code__iexact=code).first())


def warehouse_of(entity, code: str = "") -> Warehouse:
    if code:
        wh = Warehouse.objects.filter(entity=entity, code=code).first()
        if wh is None:
            raise ValidationError({"warehouse": ["Magasin inconnu."]})
        return wh
    return stock.default_warehouse(entity)


def lookup(*, actor, entity, code: str) -> dict:
    ensure_perm(actor, "stock.view", entity_id=entity.pk)
    p = find(entity, code)
    if p is None:
        raise ValidationError({"code": [f"Aucun article pour le code « {code} »."]})
    whs = Warehouse.objects.filter(entity=entity).order_by("-is_default", "name")
    return {"product": {"id": str(p.pk), "name": p.name, "code": p.code, "barcode": p.barcode, "kind": p.kind},
            "stock": [{"warehouse": w.code, "name": w.name, "available": n(stock.available(p, w))} for w in whs],
            "default_kind": str(get_setting(NAME, "default_kind", entity=entity.pk, user=actor) or "issue")}


def n(v) -> str:
    """Quantity without trailing zeros (7.000 → 7, 2.50 → 2.5)."""
    v = Decimal(v)
    return f"{v.normalize():f}" if v else "0"


def _qty(value) -> Decimal:
    try:
        q = Decimal(str(value).replace(",", "."))
    except (InvalidOperation, ValueError):
        raise ValidationError({"quantity": ["Quantité invalide."]}) from None
    return q


@transaction.atomic
def scan(*, actor, entity, code: str, kind: str, quantity, warehouse: str = "") -> dict:
    """RG04."""
    ensure_perm(actor, "stock.operate", entity_id=entity.pk)
    if kind not in KINDS:
        raise ValidationError({"kind": ["Opération inconnue."]})
    p = find(entity, code)
    if p is None:
        raise ValidationError({"code": [f"Aucun article pour le code « {code} »."]})
    if p.kind != "product":
        raise ValidationError({"code": ["Un service ne se stocke pas."]})
    wh = warehouse_of(entity, warehouse)
    q = _qty(quantity)
    if kind == "count":
        if q < 0:
            raise ValidationError({"quantity": ["Le comptage ne peut pas être négatif."]})
        stock.adjust(entity=entity, product=p, warehouse=wh, new_quantity=q, reason="Comptage par scan", actor=actor)
    else:
        if q <= 0:
            raise ValidationError({"quantity": ["La quantité doit être positive."]})
        stock.move(entity=entity, product=p, quantity=q, kind=kind, actor=actor, reference="scan",   # RuleError
                   source=wh if kind == "issue" else None, destination=wh if kind == "receipt" else None,
                   reason=f"{KINDS[kind]} par scan")
    return {"product": p.name, "kind": kind, "kind_label": KINDS[kind], "quantity": n(q),
            "available": n(stock.available(p, wh)), "warehouse": wh.code}


def labels(*, actor, entity, ids=None) -> list[dict]:
    ensure_perm(actor, "products.view_product", entity_id=entity.pk)
    qs = Product.objects.filter(entity=entity, kind="product").exclude(barcode="")
    if ids:
        qs = qs.filter(Q(pk__in=ids))
    return [{"id": str(p.pk), "name": p.name, "code": p.code, "barcode": p.barcode,
             "price": str(getattr(p, "sale_price", "") or ""), "ean13": is_ean13(p.barcode)}
            for p in qs.order_by("name")[:300]]
