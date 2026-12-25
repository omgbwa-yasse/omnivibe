"""T11 — idempotent defaults: completes, never overwrites (docs/03-configuration.md)."""
from __future__ import annotations

from omni.core.models import Entity

from .models import AssetType, Priority, SlaRule, TicketCategory

CATEGORIES = [("hardware", "Matériel", "Hardware"), ("software", "Logiciel", "Software"),
              ("network", "Réseau et Internet", "Network and Internet"),
              ("accounts", "Comptes et accès", "Accounts and access"), ("email", "Messagerie", "Email"),
              ("printing", "Impression", "Printing"), ("phone", "Téléphonie", "Telephony"),
              ("other", "Autre", "Other")]
SLA = {Priority.CRITICAL: (1, 4), Priority.HIGH: (4, 8), Priority.MEDIUM: (8, 24), Priority.LOW: (24, 72)}
TYPES = [("laptop", "Ordinateur portable", "Laptop", "PC", True),
         ("desktop", "Ordinateur fixe", "Desktop", "UC", True), ("monitor", "Écran", "Monitor", "ECR", False),
         ("printer", "Imprimante", "Printer", "IMP", False), ("phone", "Téléphone", "Phone", "TEL", False),
         ("network", "Équipement réseau", "Network device", "NET", False),
         ("server", "Serveur", "Server", "SRV", False), ("other", "Autre", "Other", "DIV", False)]


def _ref(model, entity: Entity, code: str, fr: str, en: str, order: int, **extra) -> bool:
    obj, created = model.objects.get_or_create(entity=entity, code=code,
                                               defaults={"labels": {"fr": fr, "en": en}, "order": order, **extra})
    if not created:
        changed = False
        for lang, text in (("fr", fr), ("en", en)):
            if not obj.labels.get(lang):
                obj.labels[lang], changed = text, True
        if changed:
            obj.save(update_fields=["labels"])
    return created


def install(entity: Entity) -> dict[str, int]:
    counts = {"categories": 0, "sla_rules": 0, "asset_types": 0}
    for i, (code, fr, en) in enumerate(CATEGORIES):
        counts["categories"] += _ref(TicketCategory, entity, code, fr, en, i)
    for priority, (resp, res) in SLA.items():
        _obj, created = SlaRule.objects.get_or_create(entity=entity, category=None, priority=priority,
                                                      defaults={"response_hours": resp, "resolution_hours": res})
        counts["sla_rules"] += created
    for i, (code, fr, en, prefix, ws) in enumerate(TYPES):
        counts["asset_types"] += _ref(AssetType, entity, code, fr, en, i, prefix=prefix, is_workstation=ws)
    return counts
