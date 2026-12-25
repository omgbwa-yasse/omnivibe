"""Idempotent defaults of module 99 (T11): fines and aid of the usual internal rules, to adjust."""
from decimal import Decimal as D

from omni.vertical import seed

from .models import AidType, PenaltyType


def install(entity) -> int:
    n = seed(PenaltyType, entity, [
        {"code": "late", "name": "Retard de cotisation", "amount": D("1000"), "automatic": "late"},
        {"code": "absence", "name": "Absence non excusée", "amount": D("2000"), "automatic": "absence"},
        {"code": "lateness", "name": "Arrivée en retard à la séance", "amount": D("500")},
        {"code": "phone", "name": "Téléphone pendant la séance", "amount": D("500")},
        {"code": "conduct", "name": "Trouble à la séance", "amount": D("2000")},
    ])
    return n + seed(AidType, entity, [
        {"code": "death", "name": "Décès (membre, conjoint, parent, enfant)", "max_amount": D("100000")},
        {"code": "illness", "name": "Maladie, hospitalisation", "max_amount": D("50000")},
        {"code": "birth", "name": "Naissance", "max_amount": D("25000"), "requires_document": False},
        {"code": "wedding", "name": "Mariage", "max_amount": D("25000"), "requires_document": False},
    ])
