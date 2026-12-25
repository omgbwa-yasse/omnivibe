"""Delivered reference values (installed for every entity, existing codes left untouched)."""
from __future__ import annotations

UNITS = [("u", "Unité", "Unit"), ("h", "Heure", "Hour"), ("d", "Jour", "Day"), ("kg", "Kilogramme", "Kilogram"),
         ("l", "Litre", "Litre"), ("m", "Mètre", "Metre"), ("m2", "Mètre carré", "Square metre"),
         ("pack", "Lot", "Pack"), ("flat", "Forfait", "Flat rate")]
CATEGORIES = [("goods", "Marchandises", "Goods"), ("supplies", "Fournitures", "Supplies"),
              ("services", "Prestations", "Services")]


def install_defaults(entity_id: int, Unit=None, Category=None) -> None:
    if Unit is None or Category is None:
        from .models import ProductCategory, UnitOfMeasure
        Unit, Category = UnitOfMeasure, ProductCategory
    for order, (code, fr, en) in enumerate(UNITS):
        Unit.objects.get_or_create(entity_id=entity_id, code=code,
                                   defaults={"labels": {"fr": fr, "en": en}, "order": order})
    for order, (code, fr, en) in enumerate(CATEGORIES):
        Category.objects.get_or_create(entity_id=entity_id, code=code,
                                       defaults={"labels": {"fr": fr, "en": en}, "order": order})
