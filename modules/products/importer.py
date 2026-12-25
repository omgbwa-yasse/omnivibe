"""What module 120 accepts from the import assistant (module 123). Rows go through create_product."""
from __future__ import annotations

from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy as _l

from omni.imports import Column, Importer, choice, normalize

from . import permissions as perms
from .models import ProductCategory, UnitOfMeasure
from .services import create_product

KINDS = {"produit": "product", "article": "product", "bien": "product", "marchandise": "product",
         "product": "product", "service": "service", "prestation": "service"}


def _reference(model, entity_id: int, value: str, field: str, context: dict) -> int | None:
    if not value.strip():
        return None
    cache = context.setdefault(model.__name__, None)
    if cache is None:
        cache = {}
        for r in model.objects.filter(entity_id=entity_id, is_active=True):
            for key in (r.code, *r.labels.values()):
                cache[normalize(key)] = r.pk
        context[model.__name__] = cache
    found = cache.get(normalize(value))
    if found is None:
        raise ValidationError({field: [_("Unknown value “%(value)s”.") % {"value": value}]})
    return found


def create_row(*, actor, entity_id: int, row: dict, context: dict) -> str:
    product = create_product(
        actor=actor, entity_id=entity_id, name=row.get("name", ""), code=row.get("code", ""),
        kind=choice(row.get("kind", ""), KINDS, default="product", field_name="kind"),
        description=row.get("description", ""),
        unit_id=_reference(UnitOfMeasure, entity_id, row.get("unit", ""), "unit", context),
        category_id=_reference(ProductCategory, entity_id, row.get("category", ""), "category", context),
        sale_price=row.get("sale_price", ""), purchase_price=row.get("purchase_price", ""),
        currency=row.get("currency", ""), barcode=row.get("barcode", ""))
    return f"{product.code} {product.name}"


IMPORTER = Importer(
    code="products", module="products", label=_l("Products and services"), permission=perms.ADD,
    create=create_row, help=_l("Blank code: the automatic code is given."),
    fields=[
        Column("code", _l("Product code"), aliases=("reference", "ref", "code article", "sku")),
        Column("name", _l("Product name"), required=True, aliases=("designation", "libelle", "nom", "article")),
        Column("kind", _l("Type"), aliases=("nature",), help=_l("Product or service; product by default.")),
        Column("category", _l("Category"), aliases=("categorie", "famille", "rayon")),
        Column("unit", _l("Unit of measure"), aliases=("unite", "um", "unite de mesure")),
        Column("sale_price", _l("Sale price"), aliases=("prix", "prix de vente", "pu", "prix unitaire", "pv")),
        Column("purchase_price", _l("Purchase price"), aliases=("prix d'achat", "pa", "cout")),
        Column("currency", _l("Currency"), aliases=("devise", "monnaie")),
        Column("barcode", _l("Barcode"), aliases=("code barre", "code-barres", "ean", "gtin")),
        Column("description", _l("Description"), aliases=("details",)),
    ],
    example=[{"Référence": "", "Désignation": "Ramette papier A4", "Catégorie": "Fournitures", "Unité": "Lot",
              "Prix de vente": "3500"}],
)
