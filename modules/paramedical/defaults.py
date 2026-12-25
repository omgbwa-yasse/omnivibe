"""Idempotent defaults (T11): common paramedical disciplines."""
from decimal import Decimal

from .models import Discipline

ITEMS = [("physio", "Kinésithérapie", "8000", 45), ("psycho", "Psychologie", "15000", 50),
         ("nutrition", "Nutrition", "10000", 45), ("speech", "Orthophonie", "10000", 45),
         ("osteo", "Ostéopathie", "15000", 45)]


def install(entity) -> int:
    n = 0
    for i, (code, name, price, minutes) in enumerate(ITEMS):
        _, new = Discipline.objects.get_or_create(entity=entity, code=code, defaults={
            "name": name, "session_price": Decimal(price), "session_minutes": minutes, "order": i,
            "is_system": True})
        n += new
    return n
