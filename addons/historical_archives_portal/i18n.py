"""French labels of the portal back office (merged into omni.vertical_i18n.FR_VERTICAL)."""
# ruff: noqa: E501

from omni.vertical_i18n import FR_VERTICAL

FR: dict[str, str] = {
    "portal account": "compte lecteur en ligne", "portal accounts": "comptes lecteurs en ligne",
    "full name": "nom complet", "Awaiting validation": "En attente de validation",
    "Validated online (first visit expected)": "Validé en ligne (première visite attendue)",
    "Rejected": "Rejeté", "Closed": "Clos", "reader card": "carte de lecteur", "last login": "dernière connexion",
    "portal request": "demande en ligne", "portal requests": "demandes en ligne",
    "Consultation in the reading room": "Consultation en salle de lecture",
    "Consultation by derogation": "Consultation par dérogation", "Reproduction": "Reproduction",
    "Submitted": "Envoyée", "Cancelled by the reader": "Annulée par le lecteur", "account": "compte",
    "visit date": "date de visite", "reason given by the reader": "motif indiqué par le lecteur",
    "reproduction": "reproduction", "communication": "communication", "reproduction order": "commande de reproduction",
    "portal page": "page du portail", "portal pages": "pages du portail", "address": "adresse", "text": "texte",
    "published": "publié", "news item": "actualité", "news items": "actualités", "published on": "publié le",
    "featured unit": "fonds mis en avant", "featured units": "fonds mis en avant", "caption": "légende",
    "search log": "recherche", "search logs": "journal des recherches", "terms": "termes", "filters": "filtres",
    "results": "résultats", "searched at": "recherché le",
}

for _k, _v in FR.items():
    FR_VERTICAL.setdefault(_k, _v)
