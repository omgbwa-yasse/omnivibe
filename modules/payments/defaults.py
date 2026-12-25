"""Idempotent defaults of module 28 (T11): the usual methods, without treasury account (set it in configuration)."""
from omni.vertical import seed

from .models import PaymentMethod


def install(entity) -> int:
    return seed(PaymentMethod, entity, [
        {"code": "cash", "name": "Espèces", "kind": "cash"},
        {"code": "mobile_money", "name": "Mobile money", "kind": "mobile_money", "requires_reference": True},
        {"code": "card", "name": "Carte bancaire", "kind": "card", "requires_reference": True},
        {"code": "bank_transfer", "name": "Virement", "kind": "bank_transfer", "requires_reference": True},
        {"code": "cheque", "name": "Chèque", "kind": "cheque", "requires_reference": True},
    ])
