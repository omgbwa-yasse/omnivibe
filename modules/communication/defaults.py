"""Idempotent defaults of module 73 (T11): inbox channels to connect, canned responses, brand placeholders."""

from omni.vertical import seed

from .models import CannedResponse, InboxChannel

CHANNELS = [("email", "Boîte de contact", "email"), ("whatsapp", "WhatsApp Business", "whatsapp"),
            ("facebook", "Page Facebook", "facebook"), ("webchat", "Chat du site web", "webchat")]
CANNED = [("bonjour", "Accueil", "bonjour",
           "Bonjour {{ name }}, merci pour votre message. Je m'appelle {{ agent }} et je m'occupe de votre demande."),
          ("horaires", "Horaires", "horaires",
           "Nos bureaux sont ouverts du lundi au vendredi de 8 h à 17 h, et le samedi de 9 h à 13 h."),
          ("rappel", "Proposition de rappel", "rappel",
           "Pouvez-vous nous indiquer un numéro et un créneau ? Un conseiller vous rappellera."),
          ("cloture", "Clôture", "cloture",
           "Nous restons à votre disposition. Belle journée de la part de toute l'équipe {{ entity }} !")]


def install(entity) -> int:
    n = seed(InboxChannel, entity, [{"code": c, "name": name, "kind": k} for c, name, k in CHANNELS])
    n += seed(CannedResponse, entity, [{"code": c, "name": name, "shortcut": sc, "body": b}
                                       for c, name, sc, b in CANNED])
    return n
