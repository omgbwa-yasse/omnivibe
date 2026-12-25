"""Delivered movement categories (T11): idempotent, never overwrite; counterpart accounts from the pack."""
from __future__ import annotations

CATEGORIES = [("sales", "Encaissements clients", "Customer receipts"),
              ("suppliers", "Paiements fournisseurs", "Supplier payments"),
              ("salaries", "Salaires", "Salaries"), ("taxes", "Impôts et taxes", "Taxes"),
              ("bank_fees", "Frais bancaires", "Bank fees"), ("transfer", "Virements internes", "Internal transfers"),
              ("cash_difference", "Écarts de caisse", "Cash differences"), ("other", "Autres", "Other")]


def install_defaults(entity_id: int) -> int:
    from omni.core.packs import finance_data

    from .models import MovementCategory
    data = finance_data(entity_id)
    accounts = getattr(data, "TREASURY_CATEGORIES", {}) if data else {}
    created = 0
    for order, (code, fr, en) in enumerate(CATEGORIES):
        obj, new = MovementCategory.objects.get_or_create(entity_id=entity_id, code=code, defaults={
            "labels": {"fr": fr, "en": en}, "order": order, "account_code": accounts.get(code, "")})
        if not new and not obj.account_code and accounts.get(code):
            obj.account_code = accounts[code]                 # complete empty fields only
            obj.save(update_fields=["account_code"])
        created += new
    return created
