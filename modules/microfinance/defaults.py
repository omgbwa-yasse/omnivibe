"""Idempotent defaults of module 66 (T11): reference lists and usual products of a microfinance institution.

Accounting rules are created without account numbers: the chart (RCSFD in the UMOA, PCEMF in the CEMAC)
is chosen by the client, and an incomplete rule posts nothing (check C04)."""
from decimal import Decimal as D

from omni.vertical import seed

from .models import (AccountingRule, Branch, EconomicSector, GuaranteeType, LoanProduct, LoanPurpose,
                     SavingsProduct)

SECTORS = [("agriculture", "Agriculture, élevage, pêche"), ("trade", "Commerce"), ("craft", "Artisanat"),
           ("services", "Services"), ("transport", "Transport"), ("housing", "Habitat"),
           ("consumption", "Consommation et besoins sociaux"), ("education", "Éducation"), ("health", "Santé")]
PURPOSES = [("stock", "Achat de marchandises", "trade"), ("equipment", "Équipement", "craft"),
            ("campaign", "Campagne agricole", "agriculture"), ("school_fees", "Frais de scolarité", "education"),
            ("housing", "Construction ou amélioration de l'habitat", "housing"),
            ("health", "Soins de santé", "health"), ("vehicle", "Moto ou véhicule de travail", "transport")]
GUARANTEES = [("guarantor", "Caution personnelle", "guarantor", "0", False),
              ("savings", "Nantissement de l'épargne", "savings", "0", False),
              ("deposit", "Dépôt de garantie", "deposit", "0", False),
              ("equipment", "Gage sur équipement ou moto", "collateral", "50", True),
              ("household", "Biens du ménage", "collateral", "70", False),
              ("land", "Titre foncier (hypothèque)", "title", "30", True)]


def install(entity) -> int:
    n = seed(Branch, entity, [{"code": "head", "name": "Siège"}])
    n += seed(EconomicSector, entity, [{"code": c, "name": name} for c, name in SECTORS])
    sectors = {s.code: s for s in EconomicSector.objects.filter(entity=entity)}
    n += seed(LoanPurpose, entity, [{"code": c, "name": name, "sector": sectors.get(s)} for c, name, s in PURPOSES])
    n += seed(GuaranteeType, entity, [{"code": c, "name": name, "behaviour": b, "haircut": D(h), "requires_document": d}
                                      for c, name, b, h, d in GUARANTEES])
    n += seed(AccountingRule, entity, [{"code": op, "name": str(label), "operation": op}
                                       for op, label in AccountingRule.OPERATIONS])
    n += seed(SavingsProduct, entity, [
        {"code": "demand", "name": "Épargne à vue", "kind": "demand", "min_balance": D("5000")},
        {"code": "booked", "name": "Épargne bloquée 12 mois", "kind": "term", "term_months": 12,
         "annual_rate": D("4.5"), "early_withdrawal_penalty": D("50")},
    ])
    return n + seed(LoanProduct, entity, [
        {"code": "trade", "name": "Crédit petit commerce", "annual_rate": D("15"), "fee_rate": D("1"),
         "insurance_rate": D("0.5"), "min_amount": D("50000"), "max_amount": D("2000000"), "max_term_months": 12,
         "max_grace_periods": 1, "guarantee_ratio": D("100"), "savings_ratio": D("10"), "late_daily_rate": D("0.1"),
         "target": "individual"},
        {"code": "group", "name": "Crédit solidaire", "method": "flat", "frequency": "biweekly", "target": "group",
         "annual_rate": D("18"), "fee_rate": D("1"), "min_amount": D("25000"), "max_amount": D("500000"),
         "max_term_months": 6, "savings_ratio": D("20"), "late_daily_rate": D("0.1")},
        {"code": "school", "name": "Crédit scolaire", "annual_rate": D("15"), "min_amount": D("20000"),
         "max_amount": D("300000"), "max_term_months": 10, "guarantee_ratio": D("50")},
        {"code": "agri", "name": "Crédit de campagne agricole", "annual_rate": D("14"), "fee_rate": D("1"),
         "min_amount": D("50000"), "max_amount": D("1500000"), "max_term_months": 9, "max_grace_periods": 6,
         "guarantee_ratio": D("100"), "savings_ratio": D("10"), "late_daily_rate": D("0.05")},
    ])
