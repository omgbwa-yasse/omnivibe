"""Delivered categories (T11), built on the accounts of the country pack. Idempotent, never overwrite; a category
is created only when its three accounts exist in the entity's chart."""
from __future__ import annotations

CATEGORIES = [
    ("software", "Logiciels et licences", "Software and licences", "21", "28", "68", "linear", 3),
    ("buildings", "Bâtiments et agencements", "Buildings and fittings", "23", "28", "68", "linear", 20),
    ("office", "Matériel et mobilier de bureau", "Office equipment and furniture", "244", "28", "68", "linear", 5),
    ("vehicles", "Matériel de transport", "Vehicles", "245", "28", "68", "linear", 4),
]


def install(entity_id: int) -> dict[str, int]:
    from .models import Category
    from .settings import _ledger_codes

    codes = _ledger_codes(entity_id)
    created = 0
    for order, (code, fr, en, asset, dep, exp, method, years) in enumerate(CATEGORIES):
        if not {asset, dep, exp} <= codes:
            continue
        _obj, new = Category.objects.get_or_create(entity_id=entity_id, code=code, defaults={
            "labels": {"fr": fr, "en": en}, "order": order, "asset_account": asset, "depreciation_account": dep,
            "expense_account": exp, "method": method, "years": years})
        created += new
    return {"categories": created}
