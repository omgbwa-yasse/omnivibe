"""Idempotent defaults of module 67 (T11): CIMA branches, usual covers and claim documents. The tax rates are those
of Cameroon as a starting point; each country pack or administrator adjusts them."""
from decimal import Decimal as D

from omni.vertical import seed

from .models import Branch, ClaimDocumentType, CoverageType


def install(entity) -> int:
    n = seed(Branch, entity, [
        {"code": "motor", "name": "Automobile", "tax_rate": D("19.25"), "compulsory": True},
        {"code": "fire", "name": "Incendie et risques divers", "tax_rate": D("19.25")},
        {"code": "liability", "name": "Responsabilité civile", "tax_rate": D("19.25")},
        {"code": "health", "name": "Santé", "tax_rate": D("0")},
        {"code": "transport", "name": "Transport (facultés)", "tax_rate": D("19.25")},
        {"code": "life", "name": "Vie et capitalisation", "is_life": True, "tax_rate": D("0")},
    ])
    br = {b.code: b for b in Branch.objects.filter(entity=entity)}
    n += seed(CoverageType, entity, [
        {"code": "motor_tpl", "name": "Responsabilité civile automobile", "branch": br["motor"], "compulsory": True},
        {"code": "motor_defence", "name": "Défense et recours", "branch": br["motor"]},
        {"code": "motor_theft", "name": "Vol et incendie", "branch": br["motor"]},
        {"code": "motor_glass", "name": "Bris de glace", "branch": br["motor"]},
        {"code": "motor_damage", "name": "Dommages tous accidents", "branch": br["motor"]},
        {"code": "motor_occupants", "name": "Individuelle conducteur et passagers", "branch": br["motor"]},
        {"code": "fire_building", "name": "Incendie des bâtiments", "branch": br["fire"]},
        {"code": "fire_contents", "name": "Incendie du contenu", "branch": br["fire"]},
        {"code": "fire_water", "name": "Dégâts des eaux", "branch": br["fire"]},
        {"code": "health_hospital", "name": "Hospitalisation", "branch": br["health"]},
        {"code": "health_outpatient", "name": "Soins ambulatoires", "branch": br["health"]},
    ])
    return n + seed(ClaimDocumentType, entity, [
        {"code": "declaration", "name": "Déclaration de sinistre signée"},
        {"code": "report", "name": "Constat amiable ou procès-verbal", "branch": br["motor"]},
        {"code": "licence", "name": "Permis de conduire et carte grise", "branch": br["motor"]},
        {"code": "estimate", "name": "Devis de réparation", "required": False},
        {"code": "invoices", "name": "Factures et justificatifs de dépenses", "required": False},
        {"code": "fire_report", "name": "Rapport des pompiers", "branch": br["fire"], "required": False},
    ])
