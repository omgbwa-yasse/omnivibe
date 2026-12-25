"""Idempotent defaults of module 24 (T11): lists, segments and message templates ready to adapt."""

from omni.vertical import seed

from .models import MailingList, MessageTemplate, Segment

LISTS = [("newsletter", "Lettre d'information", "Actualités mensuelles"),
         ("offres", "Offres et promotions", "Offres commerciales ponctuelles"),
         ("evenements", "Invitations aux événements", "Salons, webinaires, portes ouvertes")]
SEGMENTS = [("entreprises", "Entreprises", "contacts", [{"field": "kind", "op": "equals", "value": "company"}]),
            ("pistes_chaudes", "Pistes chaudes du CRM", "leads",
             [{"field": "rating", "op": "equals", "value": "hot"},
              {"field": "status", "op": "in", "value": ["new", "contacted", "qualified"]}]),
            ("douala", "Contacts de Douala", "contacts", [{"field": "city", "op": "equals", "value": "Douala"}])]
TEMPLATES = [
    ("lettre", "Lettre d'information", "email", "Les nouvelles de {{ entity }}",
     "Bonjour {{ first_name }},\n\nVoici nos dernières nouvelles.\n\nÀ bientôt,\nL'équipe {{ entity }}\n\n"
     "Se désinscrire : {{ unsubscribe_url }}"),
    ("invitation", "Invitation à un événement", "email", "{{ first_name }}, vous êtes invité(e)",
     "Bonjour {{ name }},\n\nNous serions heureux de vous accueillir à notre prochain événement.\n\n"
     "Se désinscrire : {{ unsubscribe_url }}"),
    ("promo_sms", "Offre par SMS", "sms", "",
     "{{ entity }} : -20 % cette semaine sur présentation de ce SMS. STOP au 8000"),
    ("relance_wa", "Relance WhatsApp", "whatsapp", "",
     "Bonjour {{ first_name }}, avez-vous pu consulter notre proposition ? Nous restons à votre écoute."),
]


def install(entity) -> int:
    n = seed(MailingList, entity, [{"code": c, "name": name, "description": d} for c, name, d in LISTS])
    n += seed(Segment, entity, [{"code": c, "name": name, "base": b, "rules": r} for c, name, b, r in SEGMENTS])
    n += seed(MessageTemplate, entity, [{"code": c, "name": name, "channel": ch, "subject": sub, "body": body}
                                        for c, name, ch, sub, body in TEMPLATES])
    return n
