"""Idempotent defaults of the portal: editorial pages to complete (unpublished until reviewed)."""

from omni.vertical import seed

from .models import PortalPage

PAGES = [
    ("acces", "Conditions d'accès", "Présentez-vous avec une pièce d'identité. Les documents sont consultés en salle "
     "de lecture, au crayon uniquement. Les délais de communicabilité fixés par la loi s'appliquent."),
    ("horaires", "Horaires et contact", "Du lundi au vendredi, de 8 h à 15 h 30."),
    ("guide", "Guide des fonds", "Présentation des grands ensembles de documents conservés."),
    ("reproductions", "Reproductions", "Tarifs et conditions de reproduction des documents."),
]


def install(entity) -> int:
    return seed(PortalPage, entity, [{"slug": s, "title": t, "body": b, "published": False} for s, t, b in PAGES],
                key="slug")
