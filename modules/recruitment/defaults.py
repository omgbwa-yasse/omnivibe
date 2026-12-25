"""F20 — idempotent defaults (T11): reasons, sources, rejection reasons, pipeline, scorecard, templates, pool.

`get_or_create` by code; never overwrites a customisation. Returns only the non-zero counters.
"""
from __future__ import annotations

from collections import Counter

from django.db import transaction

from .models import (
    MessageTemplate,
    PipelineStage,
    PipelineTemplate,
    RejectionReason,
    RequisitionReason,
    Scorecard,
    ScorecardCriterion,
    Source,
    TalentPool,
)

REASONS = [("CREATION", "Création de poste", False), ("REPLACE", "Remplacement", True),
           ("REINFORCE", "Renfort", False), ("SEASONAL", "Saisonnier", False)]
SOURCES = [("CAREERS", "Site carrière"), ("REFERRAL", "Cooptation"), ("SPONTANEOUS", "Candidature spontanée"),
           ("FNE", "FNE"), ("SOCIAL", "Réseau social"), ("AGENCY", "Cabinet"), ("SCHOOL", "École"),
           ("INTERNAL", "Interne"), ("TRANSFER", "Transfert")]
REJECTIONS = [("PROFILE", "Profil non adapté", "company"), ("EXPERIENCE", "Expérience insuffisante", "company"),
              ("SALARY", "Prétentions salariales", "company"), ("FILLED", "Poste pourvu", "company"),
              ("WITHDRAWN", "Désistement du candidat", "candidate"), ("UNREACHABLE", "Injoignable", "candidate")]
STAGES = [("Nouvelle", "screening"), ("Présélection", "screening"), ("Entretien RH", "interview"),
          ("Entretien manager", "interview"), ("Proposition", "offer"), ("Embauché", "hired")]
CRITERIA = [("Compétences techniques", 3), ("Expérience", 2), ("Communication", 2), ("Motivation", 2),
            ("Adéquation au poste", 3)]
SIGN = "\n\nCordialement,\n{{entity.name}}"
TEMPLATES = [
    ("ACK", "Accusé de réception", "Votre candidature : {{opening.title}}",
     "Bonjour {{candidate.first_name}},\n\nNous avons bien reçu votre candidature au poste "
     "« {{opening.title}} ». Nous reviendrons vers vous dans les meilleurs délais." + SIGN),
    ("REJECT_SCREEN", "Refus après présélection", "Votre candidature : {{opening.title}}",
     "Bonjour {{candidate.first_name}},\n\nNous vous remercions de l'intérêt porté au poste « {{opening.title}} ». "
     "Après examen, nous ne donnerons pas suite à votre candidature." + SIGN),
    ("REJECT_INTERVIEW", "Refus après entretien", "Suite à notre entretien : {{opening.title}}",
     "Bonjour {{candidate.first_name}},\n\nMerci pour le temps consacré à nos échanges. Nous avons retenu un autre "
     "profil pour le poste « {{opening.title}} »." + SIGN),
    ("INVITE", "Invitation à un entretien", "Entretien : {{opening.title}}",
     "Bonjour {{candidate.first_name}},\n\nNous vous invitons à un entretien le {{interview.date}} "
     "({{interview.place}})." + SIGN),
    ("OFFER", "Proposition d'embauche", "Proposition : {{opening.title}}",
     "Bonjour {{candidate.first_name}},\n\nNous avons le plaisir de vous proposer le poste « {{opening.title}} » "
     "à compter du {{offer.start_on}}. Merci de nous répondre avant le {{offer.respond_by}}." + SIGN),
]


@transaction.atomic
def install(entity_id: int) -> dict[str, int]:
    n: Counter = Counter()
    sys = {"is_system": True}
    for i, (code, name, repl) in enumerate(REASONS):
        n["reasons"] += RequisitionReason.objects.get_or_create(
            entity_id=entity_id, code=code, defaults={"name": name, "replacement": repl, "order": i, **sys})[1]
    for i, (code, name) in enumerate(SOURCES):
        n["sources"] += Source.objects.get_or_create(entity_id=entity_id, code=code,
                                                     defaults={"name": name, "order": i, **sys})[1]
    for i, (code, name, side) in enumerate(REJECTIONS):
        n["rejection_reasons"] += RejectionReason.objects.get_or_create(
            entity_id=entity_id, code=code, defaults={"name": name, "side": side, "order": i, **sys})[1]
    tpl, c = PipelineTemplate.objects.get_or_create(entity_id=entity_id, code="STANDARD",
                                                    defaults={"name": "Standard", **sys})
    n["pipelines"] += c
    if c:
        for i, (name, role) in enumerate(STAGES):
            PipelineStage.objects.create(template=tpl, name=name, role=role, order=i)
            n["stages"] += 1
    card, c = Scorecard.objects.get_or_create(entity_id=entity_id, code="STANDARD",
                                              defaults={"name": "Grille standard", **sys})
    n["scorecards"] += c
    if c:
        for i, (label, weight) in enumerate(CRITERIA):
            ScorecardCriterion.objects.create(scorecard=card, label=label, weight=weight, order=i)
            n["criteria"] += 1
    for i, (code, name, subject, body) in enumerate(TEMPLATES):
        n["templates"] += MessageTemplate.objects.get_or_create(
            entity_id=entity_id, code=code, defaults={"name": name, "subject": subject, "body": body, "order": i,
                                                      **sys})[1]
    n["pools"] += TalentPool.objects.get_or_create(entity_id=entity_id, code="GENERAL",
                                                   defaults={"name": "Vivier général"})[1]
    return {k: v for k, v in n.items() if v}
