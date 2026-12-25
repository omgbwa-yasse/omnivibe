"""F15 — idempotent defaults (T11): hazard categories, PPE catalogue, inspection checklists, permit types.

`get_or_create` by code; never overwrites a customisation; returns only the non-zero counters.
Permit types name qualification codes of module 129; a missing code simply cannot be met (RG16).
"""
from __future__ import annotations

from collections import Counter

from django.db import transaction

from .models import HazardCategory, InspectionTemplate, PermitType, PpeItem

CATEGORIES = [("PHYS", "Physique (bruit, chute, machines)"), ("CHEM", "Chimique"), ("BIO", "Biologique"),
              ("ERGO", "Ergonomique (postures, charges)"), ("PSY", "Psychosociale"), ("ELEC", "Électrique"),
              ("FIRE", "Incendie et explosion"), ("ROAD", "Routier et circulation")]
PPE = [("HELMET", "Casque de chantier", "Tête", "EN 397", [], 36),
       ("SHOES", "Chaussures de sécurité", "Pieds", "EN ISO 20345", ["39", "40", "41", "42", "43", "44", "45"], 12),
       ("GLOVES", "Gants de manutention", "Mains", "EN 388", ["8", "9", "10"], 3),
       ("GLASSES", "Lunettes de protection", "Yeux", "EN 166", [], 12),
       ("EARPLUG", "Bouchons d'oreilles", "Ouïe", "EN 352", [], 0),
       ("VEST", "Gilet haute visibilité", "Corps", "EN ISO 20471", ["M", "L", "XL", "XXL"], 12),
       ("HARNESS", "Harnais antichute", "Antichute", "EN 361", [], 60),
       ("MASK", "Masque FFP2", "Voies respiratoires", "EN 149", [], 0)]
CHECKLISTS = {
    ("GENERAL", "Inspection générale du site"): [
        ("exits", "Issues de secours dégagées et signalées"), ("extinguishers", "Extincteurs présents et vérifiés"),
        ("first_aid", "Trousse de secours complète"), ("ppe", "EPI portés par le personnel"),
        ("housekeeping", "Ordre et propreté des postes"), ("electric", "Armoires électriques fermées"),
        ("signage", "Signalisation de sécurité en place")],
    ("WORKSHOP", "Inspection d'atelier"): [
        ("guards", "Protecteurs des machines en place"), ("emergency_stop", "Arrêts d'urgence fonctionnels"),
        ("storage", "Stockage stable et hauteur respectée"), ("chemicals", "Produits étiquetés et rangés"),
        ("ventilation", "Ventilation en fonctionnement")],
}
PERMITS = [("HOT", "Travail par point chaud", [],
            ["Zone dégagée des matières combustibles", "Extincteur à portée", "Surveillance 1 h après les travaux"]),
           ("HEIGHT", "Travail en hauteur", ["HAUTEUR"],
            ["Harnais vérifié et ancré", "Périmètre balisé", "Conditions météo vérifiées"]),
           ("CONFINED", "Espace confiné", ["SST"],
            ["Atmosphère mesurée", "Surveillant à l'extérieur", "Moyen d'évacuation en place"]),
           ("ELEC", "Travaux électriques", ["ELEC"],
            ["Installation consignée", "Absence de tension vérifiée", "Outillage isolé"])]


@transaction.atomic
def install(entity_id: int) -> dict[str, int]:
    n: Counter = Counter()
    for i, (code, name) in enumerate(CATEGORIES):
        _o, made = HazardCategory.objects.get_or_create(entity_id=entity_id, code=code,
                                                        defaults={"name": name, "order": i, "is_system": True})
        n["hazard_categories"] += made
    for i, (code, name, cat, std, sizes, months) in enumerate(PPE):
        _o, made = PpeItem.objects.get_or_create(entity_id=entity_id, code=code, defaults={
            "name": name, "category": cat, "standard": std, "sizes": sizes, "renewal_months": months, "order": i,
            "is_system": True})
        n["ppe_items"] += made
    for i, ((code, name), items) in enumerate(CHECKLISTS.items()):
        _o, made = InspectionTemplate.objects.get_or_create(entity_id=entity_id, code=code, defaults={
            "name": name, "order": i, "is_system": True, "items": [{"code": c, "label": lab} for c, lab in items]})
        n["inspection_templates"] += made
    for i, (code, name, quals, checks) in enumerate(PERMITS):
        _o, made = PermitType.objects.get_or_create(entity_id=entity_id, code=code, defaults={
            "name": name, "order": i, "is_system": True, "qualifications": quals, "checklist": checks})
        n["permit_types"] += made
    return {k: v for k, v in n.items() if v}
