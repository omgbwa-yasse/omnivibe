"""Idempotent reference data of module 93 (T11): service levels and incident types. Zones and fares are drawn
by the operator. Never overwrites a customisation."""

from decimal import Decimal as D

from omni.vertical import seed

from .models import IncidentType, ServiceLevel


def install(entity) -> int:
    n = seed(
        ServiceLevel,
        entity,
        [
            {"code": "standard", "name": "Standard (dans la journée)", "multiplier": D("1"), "max_minutes": 480},
            {"code": "express", "name": "Express (moins de 90 min)", "multiplier": D("1.5"), "max_minutes": 90},
            {"code": "scheduled", "name": "Sur rendez-vous", "multiplier": D("1.2"), "max_minutes": 60},
        ],
    )
    n += seed(
        IncidentType,
        entity,
        [
            {"code": "absent", "name": "Destinataire absent"},
            {"code": "address", "name": "Adresse introuvable"},
            {"code": "refused", "name": "Colis refusé"},
            {"code": "damaged", "name": "Colis endommagé", "returns_to_sender": False},
            {"code": "accident", "name": "Accident ou panne", "fails_delivery": False, "returns_to_sender": False},
            {"code": "cash", "name": "Le destinataire n'a pas l'argent"},
        ],
    )
    return n
