"""Idempotent defaults (T11): standard wards of a clinic."""
from .models import Ward

WARDS = [("medicine", "Médecine", "ward"), ("surgery", "Chirurgie", "ward"), ("maternity", "Maternité", "ward"),
         ("pediatrics", "Pédiatrie", "ward"), ("emergency", "Urgences", "emergency"), ("icu", "Soins intensifs", "icu")]


def install(entity) -> int:
    created = 0
    for i, (code, name, kind) in enumerate(WARDS):
        _, new = Ward.objects.get_or_create(entity=entity, code=code,
                                            defaults={"name": name, "kind": kind, "order": i, "is_system": True})
        created += new
    return created
