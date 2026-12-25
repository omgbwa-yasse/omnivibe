"""Idempotent defaults of module 98 (T11). The network (agents, corridors, fee grids, correspondents) is
specific to each operator and is not seeded; reference lists are."""
from decimal import Decimal as D

from omni.vertical import seed

from .models import Currency, IdDocumentType, TransferPurpose


def install(entity) -> int:
    n = seed(Currency, entity, [
        {"code": "XAF", "name": "Franc CFA (BEAC)", "for_exchange": False},
        {"code": "XOF", "name": "Franc CFA (BCEAO)"},
        {"code": "EUR", "name": "Euro", "min_amount": D("10"), "max_amount": D("10000")},
        {"code": "USD", "name": "Dollar des États-Unis", "min_amount": D("10"), "max_amount": D("10000")},
        {"code": "GBP", "name": "Livre sterling", "min_amount": D("10"), "max_amount": D("5000")},
        {"code": "CNY", "name": "Yuan", "min_amount": D("100"), "max_amount": D("50000")},
        {"code": "NGN", "name": "Naira", "min_amount": D("1000"), "max_amount": D("5000000")},
    ])
    n += seed(TransferPurpose, entity, [
        {"code": "family", "name": "Soutien familial"}, {"code": "school", "name": "Frais de scolarité"},
        {"code": "health", "name": "Frais médicaux"}, {"code": "trade", "name": "Commerce", "requires_proof": True},
        {"code": "rent", "name": "Loyer"}, {"code": "gift", "name": "Cadeau, cérémonie"},
        {"code": "salary", "name": "Salaire"}, {"code": "other", "name": "Autre", "requires_proof": True},
    ])
    return n + seed(IdDocumentType, entity, [
        {"code": "cni", "name": "Carte nationale d'identité", "validity_years": 10},
        {"code": "passport", "name": "Passeport", "validity_years": 5},
        {"code": "residence", "name": "Carte de séjour", "validity_years": 2},
        {"code": "consular", "name": "Carte consulaire", "validity_years": 5},
    ])
