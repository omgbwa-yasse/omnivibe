"""Idempotent defaults of module 48 (T11): never overwrites a client's change."""

from omni.vertical import seed

from .models import ChargeType, IndexSeries, PropertyType, ReminderLevel


def install(entity) -> int:
    n = seed(
        PropertyType,
        entity,
        [
            {"code": "apartment", "name": "Appartement"},
            {"code": "studio", "name": "Studio"},
            {"code": "room", "name": "Chambre"},
            {"code": "house", "name": "Maison / villa"},
            {"code": "shop", "name": "Local commercial", "is_residential": False},
            {"code": "office", "name": "Bureau", "is_residential": False},
            {"code": "warehouse", "name": "Entrepôt", "is_residential": False},
            {"code": "building", "name": "Immeuble"},
            {"code": "land", "name": "Terrain", "is_residential": False},
        ],
    )
    n += seed(
        ChargeType,
        entity,
        [
            {"code": "water", "name": "Eau (parties communes et compteur général)"},
            {"code": "power", "name": "Électricité des parties communes"},
            {"code": "caretaker", "name": "Gardiennage"},
            {"code": "cleaning", "name": "Entretien et nettoyage"},
            {"code": "waste", "name": "Enlèvement des ordures"},
            {"code": "lift", "name": "Ascenseur (entretien courant)"},
            {"code": "insurance", "name": "Assurance de l'immeuble", "recoverable": False},
            {"code": "property_tax", "name": "Impôt foncier", "recoverable": False},
            {"code": "major_repair", "name": "Grosses réparations", "recoverable": False},
        ],
    )
    n += seed(
        ReminderLevel,
        entity,
        [
            {
                "code": "R1",
                "name": "Rappel amiable",
                "days_late": 5,
                "order": 1,
                "message": "Sauf erreur de notre part, votre loyer reste impayé.",
            },
            {
                "code": "R2",
                "name": "Relance ferme",
                "days_late": 15,
                "order": 2,
                "message": "Votre loyer reste impayé malgré notre premier rappel.",
            },
            {
                "code": "R3",
                "name": "Mise en demeure",
                "days_late": 30,
                "order": 3,
                "message": "Nous vous mettons en demeure de régler le solde sous huit jours.",
            },
        ],
    )
    n += seed(IndexSeries, entity, [{"code": "national", "name": "Indice national des loyers (à saisir)"}])
    return n
