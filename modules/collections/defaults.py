"""Delivered reminder scenario (T11): idempotent, never overwrites the entity's own wording."""
from __future__ import annotations

STEPS = [
    (1, 5, "email", "Rappel : facture(s) échue(s)",
     "Bonjour {partner},\n\nSauf erreur de notre part, {overdue} restent dus depuis le {oldest_due}. "
     "Si le règlement est déjà parti, merci de ne pas tenir compte de ce message.\n\n{entity}", False),
    (2, 15, "email", "Deuxième rappel : {overdue} à régler",
     "Bonjour {partner},\n\nMalgré notre premier rappel, {overdue} restent impayés ({days} jours de retard). "
     "Merci de régulariser sous huit jours ou de nous contacter pour convenir d'un échéancier.\n\n{entity}", False),
    (3, 30, "letter", "Mise en demeure de payer",
     "{partner},\n\nNous vous mettons en demeure de régler la somme de {overdue}, échue depuis le {oldest_due}, "
     "dans un délai de quinze jours. Intérêts de retard à ce jour : {interest}. Indemnité forfaitaire : "
     "{indemnity}.\n\n{entity}", False),
    (4, 45, "call", "Appel avant contentieux",
     "Appeler {partner} : {overdue} dus depuis {days} jours. Proposer un échéancier ou annoncer le contentieux.",
     True),
]


def install(entity_id: int) -> dict[str, int]:
    from .models import Scenario, Step

    created = 0
    sc = Scenario.objects.filter(entity_id=entity_id, is_default=True).first()
    if sc is None:
        sc = Scenario.objects.create(entity_id=entity_id, name="Relance standard", is_default=True)
        created += 1
    if not sc.steps.exists():
        for level, days, channel, subject, body, escalate in STEPS:
            Step.objects.create(entity_id=entity_id, scenario=sc, level=level, days_after_due=days, channel=channel,
                                subject=subject, body=body, escalate=escalate)
            created += 1
    return {"created": created}
