"""Idempotent defaults of module 139 (T11): prudent policies for the modules holding personal or financial data."""

from .models import ModulePolicy

READ_ONLY = ("hr", "payroll", "privacy", "accounting", "treasury", "payments", "microfinance", "hospital", "dental",
             "laboratory", "pharmacy", "money_transfer", "tontines", "webmail")
FORBIDDEN = ("ai_assistant",)


def install(entity) -> int:
    n = 0
    for module, access in [*((m, "read") for m in READ_ONLY), *((m, "none") for m in FORBIDDEN)]:
        _p, made = ModulePolicy.objects.get_or_create(entity=entity, module=module,
                                                      defaults={"access": access,
                                                                "note": "Politique prudente installée par défaut"})
        n += made
    return n
