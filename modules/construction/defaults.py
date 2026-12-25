from omni.vertical import seed

from .models import WorkUnit


def install(entity) -> int:
    return seed(WorkUnit, entity, [{"code": c, "name": n} for c, n in [
        ("m2", "m²"), ("m3", "m³"), ("ml", "mètre linéaire"), ("kg", "kg"), ("t", "tonne"), ("u", "unité"),
        ("ens", "ensemble"), ("ff", "forfait"), ("h", "heure")]])
