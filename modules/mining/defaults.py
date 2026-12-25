"""Idempotent defaults of module 85 (T11): quarry products and explosives (prices and rates to adjust)."""
from decimal import Decimal as D

from omni.vertical import seed

from .models import Explosive, Material


def install(entity) -> int:
    n = seed(Material, entity, [{"code": c, "name": nm, "royalty_per_unit": D(r)} for c, nm, r in [
        ("G0515", "Gravier 5/15", "150"), ("G1525", "Gravier 15/25", "150"), ("SAND", "Sable", "100"),
        ("LAT", "Latérite", "50"), ("BLOCK", "Moellons", "150")]])
    return n + seed(Explosive, entity, [
        {"code": "ANFO", "name": "Nitrate-fioul (ANFO)", "unit": "kg"},
        {"code": "EMUL", "name": "Émulsion encartouchée", "unit": "kg"},
        {"code": "DET", "name": "Détonateurs", "unit": "u"},
        {"code": "CORD", "name": "Cordeau détonant", "unit": "m"}])
