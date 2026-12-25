"""Attendance and leave data of the Cameroon pack, read by module 33 (modules/attendance/defaults.py, settings.py).

Plain data, no logic. Source: Code du travail (loi n° 92/007 du 14 août 1992), decree on overtime, law on public
holidays. VERIFY marks values to check on the official text before production use (docs/01b-referentiel.md §7).
"""
from __future__ import annotations

SOURCE = "Code du travail du Cameroun, décret sur les heures supplémentaires, loi sur les jours fériés (VERIFY)"

SETTINGS = {
    "work.legal_weekly_hours": "40",      # VERIFY durée légale hors agriculture
    "balance.reference_start_month": 1,   # VERIFY période de référence (année civile retenue par défaut)
    "accrual.min_days_per_month": 24,     # VERIFY mois de service : 4 semaines ou 24 jours de travail effectif
}

# (code, name, color, unit, paid, deducts, attachment, attachment_days, notice_days, max_per_request, annual_cap,
#  sex, confidential, counts_as_service, calendar_days, hr_approval, protected)
ABSENCE_TYPES = [
    ("CP", "Congé annuel payé", "#2563eb", "day", True, True, False, 0, 15, None, None, "", False, True, False,
     False, False),
    ("MAL", "Maladie", "#dc2626", "day", True, False, True, 2, 0, None, None, "", True, True, True, True, False),
    ("MAT", "Congé de maternité", "#db2777", "day", True, False, True, 7, 0, 98, None, "2", True, True, True, True,
     True),                                        # VERIFY 14 semaines
    ("PAT", "Congé de paternité", "#7c3aed", "day", True, False, True, 7, 0, 3, None, "1", False, True, False,
     True, False),                                 # VERIFY
    ("MAR", "Mariage du salarié", "#0891b2", "day", True, False, True, 7, 7, 3, None, "", False, True, False, False,
     False),                                       # VERIFY permissions exceptionnelles, plafond annuel 10 jours
    ("NAIS", "Naissance d'un enfant", "#0d9488", "day", True, False, True, 7, 0, 2, None, "", False, True, False,
     False, False),
    ("DEC", "Décès d'un proche", "#475569", "day", True, False, True, 7, 0, 3, None, "", False, True, False, False,
     False),
    ("PERM", "Permission exceptionnelle", "#64748b", "half_day", True, False, False, 0, 1, None, 10, "", False, True,
     False, False, False),                         # VERIFY 10 jours par an
    ("ANP", "Absence non payée", "#9ca3af", "day", False, False, False, 0, 2, None, None, "", False, False, False,
     True, False),
    ("AT", "Accident du travail", "#b91c1c", "day", True, False, True, 2, 0, None, None, "", True, True, True, True,
     True),
    ("FORM", "Formation", "#059669", "day", True, False, False, 0, 0, None, None, "", False, True, False, False,
     False),
    ("REC", "Récupération", "#ca8a04", "hour", True, True, False, 0, 1, None, None, "", False, True, False, False,
     False),
]

# (absence type, days per month, min seniority months, bonus days, bonus every years, min children, sex, max age)
ACCRUAL_RULES = [
    ("CP", "1.5", 0, "2", 5, 0, "", None),          # VERIFY 1,5 jour ouvrable par mois ; +2 jours par 5 ans
    ("CP", "0", 0, "2", 0, 1, "2", 21),             # VERIFY mères de moins de 21 ans : +2 jours par enfant à charge
]

# (code, name, kind, from_hour_in_week) — classification only; rates belong to 32 Paie.
OVERTIME_RULES = [
    ("HS1", "Heures sup. 41e à 48e heure", "day", 40),     # VERIFY tranches et taux du décret
    ("HS2", "Heures sup. au-delà de la 48e heure", "day", 48),
    ("HSN", "Heures sup. de nuit", "night", None),
    ("HSD", "Heures sup. du dimanche", "sunday", None),
    ("HSF", "Heures sup. des jours fériés", "holiday", None),
]

# (month, day, name) — fixed public holidays; movable ones are entered each year. VERIFY list.
FIXED_HOLIDAYS = [
    (1, 1, "Jour de l'An"),
    (2, 11, "Fête de la Jeunesse"),
    (5, 1, "Fête du Travail"),
    (5, 20, "Fête nationale"),
    (8, 15, "Assomption"),
    (12, 25, "Noël"),
]
MOVABLE_HOLIDAYS = ["Vendredi saint", "Ascension", "Aïd el-Fitr", "Aïd el-Kébir (Tabaski)", "Mouloud"]  # VERIFY
