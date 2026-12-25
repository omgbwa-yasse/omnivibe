"""T11 — idempotent defaults: completes, never overwrites (docs/03-configuration.md)."""
from __future__ import annotations

from django.db import transaction

from .models import FailureReason, ServiceType

K = ServiceType.Kind
SAFETY = {"key": "safety", "label": "Consignes de sécurité respectées", "kind": "bool", "required": True}
TEST = {"key": "tested", "label": "Essai de fonctionnement réalisé", "kind": "bool", "required": True}
TYPES = [
    ("installation", "Installation", "Installation", "INS", K.INSTALLATION, 120,
     [SAFETY, TEST, {"key": "training", "label": "Client formé à l'utilisation", "kind": "bool", "required": False}]),
    ("repair", "Dépannage", "Repair", "DEP", K.CORRECTIVE, 60,
     [SAFETY, {"key": "cause", "label": "Cause constatée", "kind": "text", "required": True}, TEST]),
    ("maintenance", "Entretien", "Maintenance", "ENT", K.PREVENTIVE, 90, [SAFETY, TEST]),
    ("inspection", "Contrôle réglementaire", "Regulatory inspection", "CTR", K.PREVENTIVE, 60,
     [SAFETY, {"key": "compliant", "label": "Installation conforme", "kind": "bool", "required": True},
      {"key": "reading", "label": "Mesure relevée", "kind": "number", "required": False}]),
    ("delivery", "Livraison et mise en service", "Delivery and commissioning", "LIV", K.INSTALLATION, 45, [TEST]),
]
REASONS = [("absent", "Client absent", "Customer absent"), ("no_access", "Accès impossible", "No access"),
           ("missing_part", "Pièce manquante", "Missing part"), ("wrong_tool", "Matériel inadapté", "Wrong equipment"),
           ("cancelled_on_site", "Annulé sur place", "Cancelled on site"), ("other", "Autre", "Other")]


def _labels(obj, fr: str, en: str) -> None:
    if any(not obj.labels.get(k) for k in ("fr", "en")):
        obj.labels = {"fr": fr, "en": en, **{k: v for k, v in obj.labels.items() if v}}
        obj.save(update_fields=["labels"])


@transaction.atomic
def install(entity) -> dict[str, int]:
    out = {"types": 0, "reasons": 0}
    for n, (code, fr, en, prefix, kind, minutes, checklist) in enumerate(TYPES, start=1):
        obj, created = ServiceType.objects.get_or_create(
            entity=entity, code=code, defaults={"labels": {"fr": fr, "en": en}, "order": n, "prefix": prefix,
                                                "kind": kind, "duration_minutes": minutes, "checklist": checklist})
        out["types"] += created
        if not created:
            _labels(obj, fr, en)
    for n, (code, fr, en) in enumerate(REASONS, start=1):
        obj, created = FailureReason.objects.get_or_create(
            entity=entity, code=code, defaults={"labels": {"fr": fr, "en": en}, "order": n})
        out["reasons"] += created
        if not created:
            _labels(obj, fr, en)
    return out
