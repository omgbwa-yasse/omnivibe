"""Country packs of legal time limits (F06, docs/03-configuration.md §3.8).

A pack ADDS rules with their legal basis; it never edits or removes the entity's own rules nor the generic
templates of defaults.py. Only limits whose source is certain are shipped: national rules not listed here stay
for the legal department to enter (and to check against the law in force — texts change)."""
from __future__ import annotations

from django.db import transaction

from .models import DeadlineRule

U = DeadlineRule.Unit

# Uniform Acts of OHADA: identical in all 17 member states.
OHADA_COUNTRIES = {"BJ", "BF", "CM", "CF", "KM", "CG", "CD", "CI", "GA", "GN", "GW", "GQ", "ML", "NE", "SN", "TD",
                   "TG"}
OHADA = [
    ("ohada_opposition_ip", "Opposition à injonction de payer", "Opposition to a payment order", "opposition", 15,
     U.DAYS, "Signification de l'ordonnance", "AUPSRVE, art. 10"),
    ("ohada_contest_seizure", "Contestation d'une saisie-attribution", "Challenge to an attachment of debts",
     "other", 1, U.MONTHS, "Dénonciation de la saisie au débiteur", "AUPSRVE, art. 170"),
    ("ohada_appeal_urgency", "Appel d'une décision du juge de l'exécution", "Appeal against an enforcement judge",
     "appeal", 15, U.DAYS, "Prononcé de la décision", "AUPSRVE, art. 49"),
    ("ohada_ccja", "Recours en cassation devant la CCJA", "Appeal to the CCJA", "cassation", 2, U.MONTHS,
     "Signification de la décision attaquée", "Règlement de procédure de la CCJA, art. 28"),
]
FRANCE = [
    ("fr_appeal", "Appel (matière contentieuse)", "Appeal (contentious)", "appeal", 1, U.MONTHS,
     "Signification du jugement", "CPC, art. 538"),
    ("fr_opposition", "Opposition", "Opposition", "opposition", 1, U.MONTHS, "Signification du jugement",
     "CPC, art. 538"),
    ("fr_cassation", "Pourvoi en cassation", "Appeal to the Court of cassation", "cassation", 2, U.MONTHS,
     "Signification de la décision", "CPC, art. 612"),
    ("fr_appellant_brief", "Conclusions de l'appelant", "Appellant's submissions", "submission", 3, U.MONTHS,
     "Déclaration d'appel", "CPC, art. 908"),
    ("fr_respondent_brief", "Conclusions de l'intimé", "Respondent's submissions", "submission", 3, U.MONTHS,
     "Notification des conclusions de l'appelant", "CPC, art. 909"),
]


def rules_for(country: str) -> list[tuple]:
    country = (country or "").upper()
    return (OHADA if country in OHADA_COUNTRIES else []) + (FRANCE if country == "FR" else [])


@transaction.atomic
def install(entity) -> int:
    """Idempotent: adds the pack rules of the entity's country that are missing; returns how many."""
    created = 0
    start = DeadlineRule.objects.filter(entity=entity).count()
    for n, (code, fr, en, kind, duration, unit, trigger, basis) in enumerate(rules_for(entity.country), start=1):
        _obj, new = DeadlineRule.objects.get_or_create(
            entity=entity, code=code,
            defaults={"labels": {"fr": fr, "en": en}, "order": start + n, "kind": kind, "duration": duration,
                      "unit": unit, "trigger": trigger, "legal_basis": basis})
        created += new
    return created
