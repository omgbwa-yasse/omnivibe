"""T11 — idempotent defaults: completes, never overwrites (docs/03-configuration.md)."""
from __future__ import annotations

from django.db import transaction

from .models import DeadlineRule, Jurisdiction, Kind, MatterType

TYPES = [
    ("litigation", "Contentieux", "Litigation", "LIT", Kind.LITIGATION, 90),
    ("pre_litigation", "Précontentieux", "Pre-litigation", "PRE", Kind.PRE_LITIGATION, 60),
    ("employment", "Social / prud'hommes", "Employment dispute", "SOC", Kind.LITIGATION, 90),
    ("recovery", "Recouvrement", "Debt recovery", "REC", Kind.PRE_LITIGATION, 30),
    ("advice", "Conseil", "Legal advice", "CON", Kind.ADVICE, None),
    ("regulatory", "Réglementaire", "Regulatory", "REG", Kind.REGULATORY, 180),
]
JURISDICTIONS = [
    ("first_instance", "Tribunal de première instance", "Court of first instance"),
    ("commercial", "Tribunal de commerce", "Commercial court"),
    ("labour", "Tribunal du travail", "Labour court"),
    ("appeal", "Cour d'appel", "Court of appeal"),
    ("supreme", "Cour suprême / CCJA", "Supreme court / CCJA"),
    ("arbitration", "Arbitrage", "Arbitration"),
    ("mediation", "Médiation", "Mediation"),
]

# Templates to adapt to the entity's law (a country pack replaces them): never presented as the law itself.
U = DeadlineRule.Unit
RULES = [
    ("appeal_1m", "Appel (modèle : 1 mois)", "Appeal (template: 1 month)", "appeal", 1, U.MONTHS,
     "Signification de la décision"),
    ("opposition_15d", "Opposition (modèle : 15 jours)", "Opposition (template: 15 days)", "opposition", 15, U.DAYS,
     "Signification de la décision"),
    ("cassation_2m", "Pourvoi (modèle : 2 mois)", "Cassation (template: 2 months)", "cassation", 2, U.MONTHS,
     "Signification de l'arrêt"),
    ("submission_15d", "Conclusions (modèle : 15 jours)", "Submissions (template: 15 days)", "submission", 15, U.DAYS,
     "Conclusions adverses"),
    ("payment_8wd", "Paiement (modèle : 8 jours ouvrés)", "Payment (template: 8 working days)", "payment", 8,
     U.WORKING_DAYS, "Mise en demeure"),
]


def _labels(obj, fr: str, en: str) -> None:
    if any(not obj.labels.get(k) for k in ("fr", "en")):
        obj.labels = {"fr": fr, "en": en, **{k: v for k, v in obj.labels.items() if v}}
        obj.save(update_fields=["labels"])


@transaction.atomic
def install(entity) -> dict[str, int]:
    out = {"types": 0, "jurisdictions": 0, "rules": 0}
    for n, (code, fr, en, prefix, kind, review) in enumerate(TYPES, start=1):
        obj, created = MatterType.objects.get_or_create(
            entity=entity, code=code, defaults={"labels": {"fr": fr, "en": en}, "order": n, "prefix": prefix,
                                                "kind": kind, "review_days": review})
        out["types"] += created
        if not created:
            _labels(obj, fr, en)
    for n, (code, fr, en) in enumerate(JURISDICTIONS, start=1):
        obj, created = Jurisdiction.objects.get_or_create(
            entity=entity, code=code, defaults={"labels": {"fr": fr, "en": en}, "order": n})
        out["jurisdictions"] += created
        if not created:
            _labels(obj, fr, en)
    for n, (code, fr, en, kind, duration, unit, trigger) in enumerate(RULES, start=1):
        obj, created = DeadlineRule.objects.get_or_create(
            entity=entity, code=code, defaults={"labels": {"fr": fr, "en": en}, "order": n, "kind": kind,
                                                "duration": duration, "unit": unit, "trigger": trigger})
        out["rules"] += created
        if not created:
            _labels(obj, fr, en)
    from .packs import install as install_pack
    out["pack_rules"] = install_pack(entity)    # legal limits of the entity's country (OHADA, France)
    return out
