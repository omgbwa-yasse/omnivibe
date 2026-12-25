"""Idempotent defaults of module 84 (T11): common species with FAO ASFIS 3-alpha codes."""
from decimal import Decimal as D

from omni.vertical import seed

from .models import FishSpecies


def install(entity) -> int:
    return seed(FishSpecies, entity, [{"code": c, "name": n, "min_size_cm": D(m)} for c, n, m in [
        ("TLP", "Tilapia du Nil", "0"), ("CLZ", "Silure africain (Clarias)", "0"), ("HET", "Heterotis", "0"),
        ("SKJ", "Bonite à ventre rayé", "40"), ("YFT", "Albacore", "50"), ("BOA", "Bar (Pseudotolithus)", "25"),
        ("SAA", "Sardinelle ronde", "15"), ("SHR", "Crevette", "0")]])
