"""Idempotent defaults of module 83 (T11): species with gestation / incubation periods."""
from omni.vertical import seed

from .models import Species


def install(entity) -> int:
    return seed(Species, entity, [{"code": c, "name": n, "gestation_days": g, "managed_as": m} for c, n, g, m in [
        ("cattle", "Bovin", 283, "animal"), ("goat", "Caprin", 150, "animal"), ("sheep", "Ovin", 147, "animal"),
        ("pig", "Porc", 114, "animal"), ("rabbit", "Lapin", 31, "animal"),
        ("broiler", "Poulet de chair", 21, "batch"), ("layer", "Poule pondeuse", 21, "batch")]])
