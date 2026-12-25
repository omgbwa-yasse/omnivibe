"""Idempotent defaults of module 142 (T11): a B2B pipeline, sources, lost reasons, activity types, scoring rules
and a three-step follow-up sequence. Nothing is overwritten; a second run creates nothing."""

from decimal import Decimal as D

from omni.vertical import seed

from .models import ActivityType, LeadSource, LostReason, Pipeline, ScoringRule, Sequence, SequenceStep, Stage

SOURCES = [("web", "Site web (formulaire)"), ("referral", "Recommandation"), ("phone", "Appel entrant"),
           ("event", "Salon / événement"), ("campaign", "Campagne marketing"), ("social", "Réseaux sociaux"),
           ("partner", "Partenaire"), ("prospecting", "Prospection")]
LOST = [("price", "Prix trop élevé"), ("competitor", "Choix d'un concurrent"), ("budget", "Pas de budget"),
        ("timing", "Projet reporté"), ("no_answer", "Plus de réponse"), ("need", "Besoin non couvert")]
TYPES = [("call", "Appel", 1, "phone"), ("meeting", "Rendez-vous", 3, "users"), ("email", "Email", 1, "mail"),
         ("followup", "Relance", 3, "bell"), ("demo", "Démonstration", 5, "presentation"),
         ("whatsapp", "Message WhatsApp", 1, "message-circle")]
STAGES = [("new", "Nouveau", "open", "10"), ("qualified", "Qualifié", "open", "25"),
          ("proposal", "Proposition", "open", "50"), ("negotiation", "Négociation", "open", "75"),
          ("won", "Gagné", "won", "100"), ("lost", "Perdu", "lost", "0")]
SCORING = [("has_email", "Email renseigné", "email", "filled", "", 10),
           ("has_phone", "Téléphone renseigné", "phone", "filled", "", 10),
           ("has_company", "Entreprise renseignée", "company_name", "filled", "", 15),
           ("decision_maker", "Décideur (directeur)", "job_title", "contains", "direct", 20),
           ("referral", "Venu par recommandation", "source", "equals", "referral", 20),
           ("budget", "Budget ≥ 1 000 000", "expected_revenue", "gte", "1000000", 15),
           ("engaged", "Au moins un échange", "activities", "gte", "1", 10)]


def install(entity) -> int:
    n = seed(LeadSource, entity, [{"code": c, "name": name} for c, name in SOURCES])
    n += seed(LostReason, entity, [{"code": c, "name": name} for c, name in LOST])
    n += seed(ActivityType, entity, [{"code": c, "name": name, "default_days": d, "icon": i}
                                     for c, name, d, i in TYPES])
    n += seed(ScoringRule, entity, [{"code": c, "name": name, "field": f, "operator": o, "value": v, "points": p}
                                    for c, name, f, o, v, p in SCORING])
    n += seed(Pipeline, entity, [{"code": "sales", "name": "Ventes", "is_default": True}])
    pipeline = Pipeline.objects.get(entity=entity, code="sales")
    for i, (c, name, kind, prob) in enumerate(STAGES):
        _, created = Stage.objects.get_or_create(entity=entity, pipeline=pipeline, code=c, defaults={
            "name": name, "kind": kind, "probability": D(prob), "order": i, "is_system": True})
        n += int(created)
    n += seed(Sequence, entity, [{"code": "relance3", "name": "Relance en 3 temps"}])
    seq = Sequence.objects.get(entity=entity, code="relance3")
    types = {t.code: t for t in ActivityType.objects.filter(entity=entity)}
    steps = [(1, 0, "call", "Premier appel de découverte", ""),
             (2, 2, "email", "Email de suivi",
              "Bonjour {{ name }},\n\nSuite à notre échange, voici les informations promises.\n\n{{ owner }}"),
             (3, 5, "followup", "Relance finale", "")]
    for pos, delay, t, subject, tpl in steps:
        _, created = SequenceStep.objects.get_or_create(entity=entity, sequence=seq, position=pos, defaults={
            "delay_days": delay, "activity_type": types[t], "subject": subject, "template": tpl})
        n += int(created)
    return n
