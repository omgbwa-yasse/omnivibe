"""Idempotent reference data of module 92 (T11): location types and discrepancy reasons. Zones depend on the
warehouses of module 19 and are created by the operator. Never overwrites a customisation."""

from decimal import Decimal as D

from omni.vertical import seed

from .models import DiscrepancyReason, LocationType


def install(entity) -> int:
    n = seed(
        LocationType,
        entity,
        [
            {"code": "rack", "name": "Rack à palettes", "capacity_pallets": 1, "max_weight_kg": D("1000")},
            {
                "code": "shelf",
                "name": "Étagère (prélèvement)",
                "capacity_pallets": 1,
                "max_weight_kg": D("200"),
                "is_pick_face": True,
            },
            {"code": "floor", "name": "Sol (masse)", "capacity_pallets": 6},
            {"code": "dock", "name": "Quai", "capacity_pallets": 20, "is_dock": True},
        ],
    )
    n += seed(
        DiscrepancyReason,
        entity,
        [
            {"code": "short", "name": "Manquant à la livraison"},
            {"code": "over", "name": "Excédent"},
            {"code": "damaged", "name": "Endommagé au transport"},
            {"code": "expiry", "name": "Durée de vie insuffisante"},
            {"code": "count", "name": "Erreur de comptage antérieure"},
            {"code": "theft", "name": "Perte ou vol"},
        ],
    )
    return n
