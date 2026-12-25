"""Idempotent defaults of module 82 (T11): common crops of Central and West Africa and operation types."""
from omni.vertical import seed

from .models import Crop, OperationType


def install(entity) -> int:
    n = seed(Crop, entity, [{"code": c, "name": nm, "family": f, "perennial": p} for c, nm, f, p in [
        ("maize", "Maïs", "Poaceae", False), ("cassava", "Manioc", "Euphorbiaceae", False),
        ("groundnut", "Arachide", "Fabaceae", False), ("beans", "Haricot", "Fabaceae", False),
        ("tomato", "Tomate", "Solanaceae", False), ("potato", "Pomme de terre", "Solanaceae", False),
        ("plantain", "Plantain", "Musaceae", True), ("cocoa", "Cacao", "Malvaceae", True),
        ("coffee", "Café", "Rubiaceae", True), ("rice", "Riz", "Poaceae", False)]])
    return n + seed(OperationType, entity, [{"code": k, "name": nm, "kind": k} for k, nm in [
        ("soil", "Préparation du sol"), ("sowing", "Semis / plantation"), ("fertilising", "Fertilisation"),
        ("spraying", "Traitement phytosanitaire"), ("irrigation", "Irrigation"), ("weeding", "Désherbage"),
        ("harvest", "Récolte")]])
