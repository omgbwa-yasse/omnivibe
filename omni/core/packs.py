"""Country packs as data (docs/groupe-finance.md §8).

A country pack is a Django app `country_packs/<iso>` that may ship a `finance.py` module with plain data:

    FRAMEWORK = "syscohada_revised"            # accounting framework of the ledger
    CURRENCY = "XAF"
    ACCOUNTS = [(code, name, kind, nature, parent_code), ...]   # see accounting.models.Account
    JOURNALS = [(code, name, kind, default_account_code), ...]
    SETTINGS = {"accounting": {...}, "tax_engine": {...}}       # values proposed to the entity
    STATEMENTS = {"balance_sheet": [...], "income_statement": [...]}
    TAXES = [{...}], TAX_GROUPS = [{...}], TAX_REGIMES = [...], TAX_MAPPINGS = [...]
    DENOMINATIONS = {"XAF": ["10000", "5000", ...]}

No module ever contains a country rule: they read this data through `finance_data()`.
"""
from __future__ import annotations

from importlib import import_module
from types import ModuleType

from omni.core.models import Entity


def pack_code(entity: Entity) -> str:
    """`pack_cm` / `cm` / blank (then the entity country) → `cm`."""
    code = (entity.country_pack or entity.country or "").lower()
    return code.removeprefix("pack_")


def finance_data(entity: Entity | int) -> ModuleType | None:
    if not isinstance(entity, Entity):
        entity = Entity.objects.get(pk=entity)
    code = pack_code(entity)
    if not code.isalpha():
        return None
    try:
        return import_module(f"country_packs.{code}.finance")
    except ModuleNotFoundError:
        return None


def available_packs() -> list[str]:
    from pathlib import Path

    import country_packs
    root = Path(country_packs.__file__).parent
    return sorted(p.parent.name for p in root.glob("*/finance.py"))
