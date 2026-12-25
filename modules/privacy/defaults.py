"""T11 — idempotent defaults: completes, never overwrites (docs/03-configuration.md)."""
from __future__ import annotations

from django.db import transaction

from .models import DataCategory

CATEGORIES = [
    ("identity", "Identité", "Identity", False),
    ("contact", "Coordonnées", "Contact details", False),
    ("professional", "Vie professionnelle", "Professional life", False),
    ("financial", "Données financières", "Financial data", False),
    ("connection", "Données de connexion", "Connection data", False),
    ("location", "Localisation", "Location", False),
    ("image", "Image et voix", "Image and voice", False),
    ("national_id", "Numéro d'identification national", "National identification number", False),
    ("health", "Santé", "Health", True),
    ("biometric", "Biométrie", "Biometrics", True),
    ("opinions", "Opinions politiques ou philosophiques", "Political or philosophical opinions", True),
    ("religion", "Convictions religieuses", "Religious beliefs", True),
    ("origin", "Origine raciale ou ethnique", "Racial or ethnic origin", True),
    ("sex_life", "Vie sexuelle", "Sex life", True),
    ("union", "Appartenance syndicale", "Trade union membership", True),
    ("offences", "Condamnations et infractions", "Criminal convictions and offences", True),
]


def _labels(obj, fr: str, en: str) -> None:
    if any(not obj.labels.get(k) for k in ("fr", "en")):
        obj.labels = {"fr": fr, "en": en, **{k: v for k, v in obj.labels.items() if v}}
        obj.save(update_fields=["labels"])


@transaction.atomic
def install(entity) -> dict[str, int]:
    out = {"categories": 0}
    for n, (code, fr, en, sensitive) in enumerate(CATEGORIES, start=1):
        obj, created = DataCategory.objects.get_or_create(
            entity=entity, code=code, defaults={"labels": {"fr": fr, "en": en}, "order": n, "sensitive": sensitive})
        out["categories"] += created
        if not created:
            _labels(obj, fr, en)
    return out
