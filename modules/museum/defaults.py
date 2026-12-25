"""Idempotent defaults of module 72 (T11): a starting object-name list (extend with a thesaurus)."""
from omni.vertical import seed

from .models import ObjectName


def install(entity) -> int:
    return seed(ObjectName, entity, [{"code": c, "name": n} for c, n in [
        ("mask", "Masque"), ("statue", "Statue"), ("textile", "Textile"), ("jewel", "Parure, bijou"),
        ("musical", "Instrument de musique"), ("weapon", "Arme"), ("pottery", "Céramique"),
        ("painting", "Peinture"), ("photo", "Photographie"), ("document", "Document, manuscrit"),
        ("furniture", "Mobilier"), ("tool", "Outil")]])
