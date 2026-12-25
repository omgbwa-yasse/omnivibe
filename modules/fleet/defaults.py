"""T11 — idempotent defaults: vehicle and document types. Never overwrites a customer's change."""
from __future__ import annotations

from .models import DocumentType, VehicleType

VEHICLE_TYPES = [
    ("car", "Voiture", "Car", "B", 400, "1.0"),
    ("van", "Utilitaire léger", "Van", "B", 1200, "8.0"),
    ("truck", "Camion porteur", "Rigid truck", "C", 8000, "35.0"),
    ("semi", "Semi-remorque", "Articulated truck", "CE", 25000, "80.0"),
    ("motorbike", "Moto", "Motorbike", "A", 30, "0.1"),
    ("tricycle", "Tricycle", "Tricycle", "A", 500, "2.0"),
    ("minibus", "Minibus", "Minibus", "D", None, None),
]
DOCUMENT_TYPES = [
    ("insurance", "Assurance", "Insurance", True),
    ("inspection", "Visite technique", "Roadworthiness test", True),
    ("registration", "Carte grise", "Registration certificate", True),
    ("road_tax", "Vignette", "Road tax", True),
    ("transport_licence", "Licence de transport", "Transport licence", False),
    ("parking_permit", "Carte de stationnement", "Parking permit", False),
]


def install(entity) -> dict:
    n = {"vehicle_types": 0, "document_types": 0}
    for i, (code, fr, en, cat, kg, m3) in enumerate(VEHICLE_TYPES):
        _, created = VehicleType.objects.get_or_create(
            entity=entity, code=code,
            defaults={"labels": {"fr": fr, "en": en}, "order": i, "licence_category": cat, "capacity_kg": kg,
                      "capacity_m3": m3})
        n["vehicle_types"] += created
    for i, (code, fr, en, mandatory) in enumerate(DOCUMENT_TYPES):
        _, created = DocumentType.objects.get_or_create(
            entity=entity, code=code, defaults={"labels": {"fr": fr, "en": en}, "order": i, "mandatory": mandatory})
        n["document_types"] += created
    return n
