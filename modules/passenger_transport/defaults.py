"""Idempotent reference data of module 64 (T11): travel classes, passenger types, seat layouts."""

from decimal import Decimal as D

from omni.vertical import seed

from .models import PassengerType, SeatLayout, TravelClass


def install(entity) -> int:
    n = seed(TravelClass, entity, [
        {"code": "standard", "name": "Standard", "coefficient": D("1"), "free_baggage_kg": 20},
        {"code": "classic", "name": "Classique climatisé", "coefficient": D("1.2"), "free_baggage_kg": 25},
        {"code": "vip", "name": "VIP", "coefficient": D("1.5"), "free_baggage_kg": 30},
    ])
    n += seed(PassengerType, entity, [
        {"code": "adult", "name": "Adulte"},
        {"code": "child", "name": "Enfant (moins de 12 ans)", "discount": D("50"), "proof_required": True},
        {"code": "student", "name": "Élève ou étudiant", "discount": D("20"), "proof_required": True},
        {"code": "senior", "name": "Senior (65 ans et plus)", "discount": D("30"), "proof_required": True},
    ])
    n += seed(SeatLayout, entity, [
        {"code": "coach70", "name": "Car 70 places (2 + 3)", "rows": 14, "per_row": 5},
        {"code": "coach50", "name": "Car 50 places (2 + 2)", "rows": 13, "per_row": 4, "blocked": [1, 2]},
        {"code": "coaster30", "name": "Minibus 30 places", "rows": 10, "per_row": 3},
    ])
    return n
