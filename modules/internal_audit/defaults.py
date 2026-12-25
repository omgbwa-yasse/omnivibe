"""T11 — idempotent defaults: completes, never overwrites (docs/03-configuration.md)."""
from __future__ import annotations

from django.db import transaction

from .models import AuditType

TYPES = [
    ("compliance", "Conformité", "Compliance", "CONF", "Lois, règlements et procédures internes", [
        "Les obligations applicables sont recensées et tenues à jour.",
        "Les procédures internes couvrent ces obligations.",
        "Un échantillon d'opérations respecte les procédures.",
        "Les écarts passés ont été traités.",
    ]),
    ("financial", "Financier", "Financial", "FIN", "SYSCOHADA / IFRS, contrôle interne comptable", [
        "Les rapprochements bancaires sont faits et revus chaque mois.",
        "Les engagements de dépenses respectent les délégations de signature.",
        "Les immobilisations inventoriées concordent avec la comptabilité.",
        "Les écritures manuelles sont justifiées et validées.",
        "La séparation des tâches est respectée (engager, payer, comptabiliser).",
    ]),
    ("operational", "Opérationnel", "Operational", "OPS", "IIA — efficacité et efficience des processus", [
        "Le processus est décrit et connu des acteurs.",
        "Les indicateurs de performance sont suivis.",
        "Les contrôles clés sont réalisés et tracés.",
        "Les risques du processus sont identifiés et maîtrisés.",
    ]),
    ("it", "Systèmes d'information", "Information systems", "SI", "ISO/IEC 27001, COBIT", [
        "Les droits d'accès sont revus périodiquement.",
        "Les comptes des partants sont désactivés sans délai.",
        "Les sauvegardes sont faites et leur restauration testée.",
        "Les changements en production suivent une procédure validée.",
    ]),
    ("quality", "Qualité ISO 9001", "Quality ISO 9001", "QUA", "ISO 9001 §9.2, ISO 19011", [
        "Les informations documentées du processus sont maîtrisées (§7.5).",
        "Les objectifs qualité sont fixés et mesurés (§6.2).",
        "Les non-conformités sont traitées et les causes analysées (§10.2).",
        "Les résultats du dernier audit ont été suivis (§9.2.2).",
    ]),
]


def _labels(obj, fr: str, en: str) -> None:
    if any(not obj.labels.get(k) for k in ("fr", "en")):
        obj.labels = {"fr": fr, "en": en, **{k: v for k, v in obj.labels.items() if v}}
        obj.save(update_fields=["labels"])


@transaction.atomic
def install(entity) -> dict[str, int]:
    out = {"types": 0}
    for n, (code, fr, en, prefix, standard, checklist) in enumerate(TYPES, start=1):
        obj, created = AuditType.objects.get_or_create(
            entity=entity, code=code, defaults={"labels": {"fr": fr, "en": en}, "order": n, "prefix": prefix,
                                                "standard": standard, "checklist": checklist})
        out["types"] += created
        if not created:
            _labels(obj, fr, en)
    return out
