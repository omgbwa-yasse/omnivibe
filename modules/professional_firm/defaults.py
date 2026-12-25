"""Idempotent defaults of module 68 (T11): usual practice areas of law and accounting firms."""
from omni.vertical import seed

from .models import ActivityCode, Court, ExpenseType, PracticeArea


def install(entity) -> int:
    n = seed(PracticeArea, entity, [
        {"code": "corporate", "name": "Droit des affaires (OHADA)"},
        {"code": "litigation", "name": "Contentieux", "default_deadline_days": 15},
        {"code": "labour", "name": "Droit social"},
        {"code": "tax", "name": "Fiscalité", "default_deadline_days": 10},
        {"code": "bookkeeping", "name": "Tenue comptable"},
        {"code": "audit", "name": "Audit et commissariat aux comptes"},
        {"code": "payroll", "name": "Paie et déclarations sociales", "default_deadline_days": 5},
    ])
    n += seed(ActivityCode, entity, [
        {"code": "draft", "name": "Rédaction"}, {"code": "hearing", "name": "Audience"},
        {"code": "advice", "name": "Consultation, conseil"}, {"code": "research", "name": "Recherches"},
        {"code": "meeting", "name": "Rendez-vous client"}, {"code": "travel", "name": "Déplacement"},
        {"code": "bookkeeping", "name": "Saisie comptable"}, {"code": "admin", "name": "Administratif interne",
                                                                "billable": False},
    ])
    n += seed(ExpenseType, entity, [
        {"code": "court", "name": "Frais de greffe"}, {"code": "bailiff", "name": "Huissier"},
        {"code": "stamps", "name": "Timbres et enregistrement"}, {"code": "notary", "name": "Frais de notaire"},
        {"code": "travel", "name": "Frais de déplacement", "taxable": True},
        {"code": "copies", "name": "Copies et courrier", "taxable": True},
    ])
    return n + seed(Court, entity, [
        {"code": "tpi", "name": "Tribunal de première instance"}, {"code": "tgi", "name": "Tribunal de grande instance"},
        {"code": "tcom", "name": "Tribunal de commerce"}, {"code": "ca", "name": "Cour d'appel"},
        {"code": "cs", "name": "Cour suprême"}, {"code": "ccja", "name": "CCJA (OHADA)", "city": "Abidjan"},
        {"code": "tax", "name": "Administration fiscale"},
    ])
