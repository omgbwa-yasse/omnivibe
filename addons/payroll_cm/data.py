"""Payroll pack for Cameroon (mandatory add-on of module 32). Plain data read by `modules.payroll.defaults`.

Every rate, ceiling and scale carries its date of effect and its source. `VERIFY = True` marks a value that
must be confirmed by a lawyer or chartered accountant before the first real payroll (docs/01b § 7): the
sources found on 21/12/2026 are mostly secondary and partly contradictory (CAC method, RAV and TDL brackets,
SMIG not found). Correcting a value means adding a new dated version, never editing a used one.
"""
from __future__ import annotations

import datetime as dt

FROM = dt.date(2016, 1, 1)                  # first date of the values (CNPS ceiling decree of 2016)
TAX_FROM = dt.date(2025, 1, 1)              # values read for the 2025 finance law (not checked: VERIFY)

CNPS = "Décret 2016 (plafond 750 000) ; CNPS"
CGI = "Code général des impôts, traitements et salaires"
VERIFY = True

# Parameters proposed to the entity (module defaults otherwise).
SETTINGS = {
    "proration.method": "thirty",           # VERIFY: 30-day month usual in Cameroon payroll practice
    "privacy.keep_years": 10,               # OHADA accounting records (10 years)
}

# Source of 33 Présences / 78 Planning → item code (P06).
MAPPING = {
    "overtime.HS1": "HS1",
    "overtime.HS2": "HS2",
    "overtime.HSN": "HSN",
    "overtime.HSD": "HSD",
    "overtime.HSF": "HSF",
    "absence.unpaid": "ABS_NP",
    "shifts.night": "PRIME_NUIT",
    "shifts.on_call": "ASTREINTE",
}

# (code, name, employer number placeholder)
AGENCIES = [
    ("CNPS", "Caisse nationale de prévoyance sociale"),
    ("DGI", "Direction générale des impôts"),
    ("COMMUNE", "Commune (taxe de développement local)"),
    ("CRTV", "Redevance audiovisuelle (collectée par la DGI)"),
]

# (code, name, ceiling constant)
BASES = [
    ("BRUT", "Salaire brut", ""),
    ("COTIS_CNPS", "Salaire cotisable CNPS", "PLAFOND_CNPS"),
    ("IMPOSABLE", "Salaire brut imposable", ""),
]

# (code, name, unit, value, valid_from, source, verify)
CONSTANTS = [
    ("SMIG", "Salaire minimum interprofessionnel garanti (mensuel)", "amount", "41875", dt.date(2023, 1, 1),
     "Décret fixant le SMIG — référence à fournir", VERIFY),
    ("PLAFOND_CNPS", "Plafond mensuel des cotisations CNPS", "amount", "750000", FROM, CNPS, False),
    ("PVID_S", "Pension vieillesse, invalidité, décès — part salariale", "percent", "4.2", FROM, CNPS, VERIFY),
    ("PVID_P", "Pension vieillesse, invalidité, décès — part patronale", "percent", "4.2", FROM, CNPS, VERIFY),
    ("PF_GEN", "Prestations familiales — régime général", "percent", "7", FROM, CNPS, VERIFY),
    ("PF_AGRI", "Prestations familiales — régime agricole", "percent", "5.65", FROM, CNPS, VERIFY),
    ("PF_ENS", "Prestations familiales — enseignement privé", "percent", "3.7", FROM, CNPS, VERIFY),
    ("AT_A", "Accidents du travail — classe A", "percent", "1.75", FROM, CNPS, VERIFY),
    ("AT_B", "Accidents du travail — classe B", "percent", "2.5", FROM, CNPS, VERIFY),
    ("AT_C", "Accidents du travail — classe C", "percent", "5", FROM, CNPS, VERIFY),
    ("ABATTEMENT", "Abattement forfaitaire pour frais professionnels", "percent", "30", TAX_FROM, CGI, VERIFY),
    ("DEDUCTION_ANNUELLE", "Déduction annuelle sur le revenu imposable", "amount", "500000", TAX_FROM, CGI, VERIFY),
    ("SEUIL_IRPP", "Seuil mensuel de non-retenue de l'IRPP", "amount", "62000", TAX_FROM, CGI, VERIFY),
    ("CAC", "Centimes additionnels communaux (% de l'IRPP)", "percent", "10", TAX_FROM, CGI, VERIFY),
    ("CFC_S", "Crédit foncier — part salariale", "percent", "1", TAX_FROM, CGI, VERIFY),
    ("CFC_P", "Crédit foncier — part patronale", "percent", "1.5", TAX_FROM, CGI, VERIFY),
    ("FNE", "Fonds national de l'emploi (patronal)", "percent", "1", TAX_FROM, CGI, VERIFY),
    ("MAJ_HS1", "Majoration heures sup. 41e à 48e heure", "percent", "20", FROM, "Décret sur les heures sup.", VERIFY),
    ("MAJ_HS2", "Majoration heures sup. au-delà de la 48e heure", "percent", "30", FROM, "idem", VERIFY),
    ("MAJ_HSN", "Majoration heures sup. de nuit", "percent", "50", FROM, "idem", VERIFY),
    ("MAJ_HSD", "Majoration heures sup. du dimanche", "percent", "40", FROM, "idem", VERIFY),
    ("MAJ_HSF", "Majoration heures sup. des jours fériés", "percent", "50", FROM, "idem", VERIFY),
]

# (code, name, mode, valid_from, source, verify, [(lower, upper, rate %, amount)])
SCALES = [
    ("IRPP", "Barème annuel de l'IRPP", "progressive", TAX_FROM, CGI, VERIFY, [
        ("0", "2000000", "10", "0"), ("2000000", "3000000", "15", "0"),
        ("3000000", "5000000", "25", "0"), ("5000000", None, "35", "0")]),
    ("RAV", "Redevance audiovisuelle (mensuelle)", "threshold", TAX_FROM, CGI, VERIFY, [
        ("0", "50000", "0", "0"), ("50001", "100000", "0", "750"), ("100001", "200000", "0", "1950"),
        ("200001", "300000", "0", "3250"), ("300001", "400000", "0", "4550"), ("400001", "500000", "0", "5850"),
        ("500001", "600000", "0", "7150"), ("600001", "700000", "0", "8450"), ("700001", "800000", "0", "9750"),
        ("800001", "900000", "0", "11050"), ("900001", "1000000", "0", "12350"), ("1000001", None, "0", "13000")]),
    ("TDL", "Taxe de développement local (mensuelle)", "threshold", TAX_FROM, CGI, VERIFY, [
        ("0", "62000", "0", "0"), ("62001", "75000", "0", "250"), ("75001", "100000", "0", "500"),
        ("100001", "125000", "0", "750"), ("125001", "150000", "0", "1000"), ("150001", "200000", "0", "1250"),
        ("200001", "250000", "0", "1500"), ("250001", "300000", "0", "2000"), ("300001", "500000", "0", "2250"),
        ("500001", None, "0", "2500")]),
    # Seizable part of the monthly pay (A04): progressive share per bracket. VERIFY: decree on wage seizure.
    ("QUOTITE", "Quotité saisissable du salaire", "progressive", FROM, "Code du travail, retenues sur salaire",
     VERIFY, [("0", "20000", "10", "0"), ("20000", "50000", "20", "0"), ("50000", None, "33.33", "0")]),
]

ALL_BASES = ["BRUT", "COTIS_CNPS", "IMPOSABLE"]
HS = "arrondi(quantite * salaire_base / heures * (1 + const(\"{c}\") / 100), 0)"

# (code, name, kind, order, printable, agency, version) — version keys: base, rate, amount, employer_rate,
# employer_amount, bases, account_debit, account_credit (SYSCOHADA, for payroll_accounting_link).
ITEMS = [
    ("SALBASE", "Salaire de base", "earning", 10, True, "", {
        "amount": "arrondi(salaire_base * prorata, 0)", "bases": ALL_BASES, "account_debit": "661"}),
    ("ANCIEN", "Prime d'ancienneté", "earning", 20, True, "", {
        "amount": "montant", "bases": ALL_BASES, "account_debit": "661"}),
    ("TRANSPORT", "Indemnité de transport", "earning", 30, True, "", {
        "amount": "montant", "bases": ["BRUT"], "account_debit": "663"}),
    ("LOGEMENT", "Indemnité de logement", "earning", 31, True, "", {
        "amount": "montant", "bases": ALL_BASES, "account_debit": "663"}),
    ("PRIME", "Prime exceptionnelle", "earning", 35, True, "", {
        "amount": "montant", "bases": ALL_BASES, "account_debit": "661"}),
    ("HS1", "Heures sup. 41e à 48e heure", "earning", 40, True, "", {
        "amount": HS.format(c="MAJ_HS1"), "bases": ALL_BASES, "account_debit": "661"}),
    ("HS2", "Heures sup. au-delà de la 48e heure", "earning", 41, True, "", {
        "amount": HS.format(c="MAJ_HS2"), "bases": ALL_BASES, "account_debit": "661"}),
    ("HSN", "Heures sup. de nuit", "earning", 42, True, "", {
        "amount": HS.format(c="MAJ_HSN"), "bases": ALL_BASES, "account_debit": "661"}),
    ("HSD", "Heures sup. du dimanche", "earning", 43, True, "", {
        "amount": HS.format(c="MAJ_HSD"), "bases": ALL_BASES, "account_debit": "661"}),
    ("HSF", "Heures sup. des jours fériés", "earning", 44, True, "", {
        "amount": HS.format(c="MAJ_HSF"), "bases": ALL_BASES, "account_debit": "661"}),
    ("PRIME_NUIT", "Prime de travail de nuit", "earning", 45, True, "", {
        "amount": "montant", "bases": ALL_BASES, "account_debit": "661"}),
    ("ASTREINTE", "Indemnité d'astreinte", "earning", 46, True, "", {
        "amount": "montant", "bases": ALL_BASES, "account_debit": "661"}),
    ("ABS_NP", "Absences non payées", "earning", 50, True, "", {
        "amount": "-arrondi(quantite * salaire_base / 30, 0)", "bases": ALL_BASES, "account_debit": "661"}),
    ("ICP", "Indemnité compensatrice de congés payés", "earning", 60, True, "", {
        "amount": "arrondi(quantite * salaire_base / 30, 0)", "bases": ALL_BASES, "account_debit": "661"}),
    ("PREAVIS", "Indemnité compensatrice de préavis", "earning", 61, True, "", {
        "amount": "montant", "bases": ALL_BASES, "account_debit": "661"}),
    ("IND_LIC", "Indemnité de licenciement ou de départ", "earning", 62, True, "", {
        "amount": "montant", "bases": ["BRUT"], "account_debit": "668"}),
    ("PVID", "CNPS pension (PVID)", "contribution", 100, True, "CNPS", {
        "base": 'base("COTIS_CNPS")', "rate": 'const("PVID_S")', "employer_rate": 'const("PVID_P")',
        "account_debit": "664", "account_credit": "431"}),
    ("PF", "CNPS prestations familiales", "contribution", 110, True, "CNPS", {
        "base": 'base("COTIS_CNPS")',
        "employer_rate": 'si(regime_pf == "agricole", const("PF_AGRI"), si(regime_pf == "enseignement", '
                         'const("PF_ENS"), const("PF_GEN")))',
        "account_debit": "664", "account_credit": "431"}),
    ("AT", "CNPS accidents du travail", "contribution", 120, True, "CNPS", {
        "base": 'base("COTIS_CNPS")',
        "employer_rate": 'si(classe_at == "A", const("AT_A"), si(classe_at == "B", const("AT_B"), const("AT_C")))',
        "account_debit": "664", "account_credit": "431"}),
    ("IRPP", "Impôt sur le revenu (IRPP)", "tax", 200, True, "DGI", {
        "base": 'base("IMPOSABLE")',
        "amount": 'si(base("IMPOSABLE") < const("SEUIL_IRPP"), 0, arrondi(bareme("IRPP", max(0, '
                  'base("IMPOSABLE") * 12 * (1 - const("ABATTEMENT") / 100) - rub("PVID") * 12 '
                  '- const("DEDUCTION_ANNUELLE"))) / 12, 0))',
        "account_credit": "447"}),
    ("CAC", "Centimes additionnels communaux", "tax", 210, True, "DGI", {
        "amount": 'arrondi(rub("IRPP") * const("CAC") / 100, 0)', "account_credit": "447"}),
    ("CFC", "Crédit foncier", "contribution", 220, True, "DGI", {
        "base": 'base("IMPOSABLE")', "rate": 'const("CFC_S")', "employer_rate": 'const("CFC_P")',
        "account_debit": "641", "account_credit": "447"}),
    ("FNE", "Fonds national de l'emploi", "contribution", 230, True, "DGI", {
        "base": 'base("IMPOSABLE")', "employer_rate": 'const("FNE")', "account_debit": "641",
        "account_credit": "447"}),
    ("RAV", "Redevance audiovisuelle", "tax", 240, True, "CRTV", {
        "amount": 'bareme("RAV", base("BRUT"))', "account_credit": "447"}),
    ("TDL", "Taxe de développement local", "tax", 250, True, "COMMUNE", {
        "amount": 'bareme("TDL", salaire_base)', "account_credit": "447"}),
    ("AVANCE", "Avance sur salaire", "deduction", 300, True, "", {
        "amount": "montant", "account_credit": "421"}),
]

# Items of each profile (ordered by the item order). Night and on-call items are off by default (convention).
STANDARD = ["SALBASE", "ANCIEN", "TRANSPORT", "LOGEMENT", "PRIME", "HS1", "HS2", "HSN", "HSD", "HSF", "ABS_NP",
            "ICP", "PREAVIS", "IND_LIC", "PVID", "PF", "AT", "IRPP", "CAC", "CFC", "FNE", "RAV", "TDL", "AVANCE"]
PROFILES = {
    "STANDARD": ("Employés et agents de maîtrise", STANDARD),
    "CADRE": ("Cadres", STANDARD),
    "STAGIAIRE": ("Stagiaires (sans cotisations)", ["SALBASE", "TRANSPORT", "PRIME", "ABS_NP"]),
}

# (code, name, agency, periodicity, due_day, columns)
DECLARATIONS = [
    ("DIPE", "Déclaration des impôts et cotisations du personnel employé", "DGI", "monthly", 15,
     ["B:BRUT", "B:COTIS_CNPS", "B:IMPOSABLE", "I:IRPP", "I:CAC", "I:PVID", "E:PVID", "E:PF", "E:AT", "I:CFC",
      "E:CFC", "E:FNE", "I:RAV", "I:TDL"]),
]

# Choices offered for the employer registration (C04).
FAMILY_REGIMES = ["general", "agricole", "enseignement"]
RISK_CLASSES = ["A", "B", "C"]
