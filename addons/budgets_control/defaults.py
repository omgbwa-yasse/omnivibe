from decimal import Decimal

from omni.vertical import seed

from .models import AlertLevel


def install(entity) -> int:
    return seed(
        AlertLevel,
        entity,
        [
            {"code": "attention", "name": "Attention", "threshold": Decimal("5"), "tone": "info", "notify": False},
            {"code": "alerte", "name": "Alerte", "threshold": Decimal("10"), "tone": "warn"},
            {"code": "critique", "name": "Dépassement critique", "threshold": Decimal("25"), "tone": "danger"},
        ],
    )
