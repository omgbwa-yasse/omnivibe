"""Idempotent defaults of module 71 (T11)."""
from decimal import Decimal as D

from omni.vertical import seed

from .models import ItemType, PatronCategory


def install(entity) -> int:
    n = seed(ItemType, entity, [
        {"code": "BOOK", "name": "Livre", "loan_days": 21},
        {"code": "SHORT", "name": "Prêt court (nouveautés)", "loan_days": 7},
        {"code": "REF", "name": "Consultation sur place", "loanable": False},
        {"code": "AV", "name": "Audiovisuel", "loan_days": 7},
        {"code": "SERIAL", "name": "Périodique", "loan_days": 7},
    ])
    return n + seed(PatronCategory, entity, [
        {"code": "ADULT", "name": "Adulte", "max_loans": 5, "fine_per_day": D("100"), "max_fines": D("2000")},
        {"code": "CHILD", "name": "Jeune", "max_loans": 3, "fine_per_day": D("50"), "max_fines": D("1000")},
        {"code": "STUDENT", "name": "Étudiant", "max_loans": 6, "max_renewals": 2, "fine_per_day": D("100"),
         "max_fines": D("2000")},
        {"code": "STAFF", "name": "Personnel", "max_loans": 10, "max_renewals": 3},
    ])
