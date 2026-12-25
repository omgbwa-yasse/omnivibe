"""HR data of the Cameroon pack, read by module 31 (modules/hr/defaults.py and settings.py).

Plain data, no logic. Source: Code du travail (loi n° 92/007 du 14 août 1992) and its decrees.
VERIFY marks values to check on the official text before production use (docs/01b-referentiel.md §7);
they are proposals the client can change, never constants of the module.
"""
from __future__ import annotations

SOURCE = "Code du travail du Cameroun, loi n° 92/007 du 14 août 1992 (valeurs à vérifier : VERIFY)"

# Values proposed to the entity when it has not set the parameter itself.
SETTINGS = {
    "hire.declaration_days": 8,          # VERIFY délai de déclaration d'embauche à la CNPS
    "age.minimum": 14,                   # VERIFY âge minimum d'admission à l'emploi
    "age.majority": 21,                  # VERIFY majorité civile
    "dependents.child_age_limit": 18,    # VERIFY
    "dependents.school_age_limit": 21,   # VERIFY
    "dependents.max_spouses": 4,         # régime polygamique reconnu par l'état civil ; VERIFY plafond retenu
    "contract.visa_for_foreigners": True,  # VERIFY visa du contrat des travailleurs étrangers
    "fte.weekly_hours": "40",            # durée légale non agricole ; VERIFY
}

# (code, name, kind, max_duration_months, max_renewals, requires_visa)
CONTRACT_TYPES = [
    ("CDI", "Contrat à durée indéterminée", "permanent", None, None, False),
    ("CDD", "Contrat à durée déterminée", "fixed_term", 24, 1, False),       # VERIFY 2 ans, renouvelable une fois
    ("TT", "Contrat de travail temporaire", "temporary", None, None, False),
    ("APP", "Contrat d'apprentissage", "apprenticeship", None, None, False),
    ("STG", "Convention de stage", "internship", 6, 1, False),
]

# (contract type code, category or "" for all, max months, max renewals)
PROBATION_RULES = [
    ("CDI", "", 6, 1),     # VERIFY durées d'essai par catégorie (décret d'application)
    ("CDD", "", 1, 0),     # VERIFY
]

# (category or "" for all, minimum seniority in months, notice days)
NOTICE_RULES = [
    ("", 0, 15),           # VERIFY préavis par catégorie et ancienneté (décret d'application)
    ("", 12, 30),
    ("", 60, 60),
]

# (code, name, requires_notice, requires_motive, severance_eligible, allowed_when_protected, is_dismissal)
EXIT_REASONS = [
    ("RESIGN", "Démission", True, False, False, True, False),
    ("DISM_PERS", "Licenciement pour motif personnel", True, True, True, False, True),
    ("DISM_ECO", "Licenciement pour motif économique", True, True, True, False, True),
    ("GROSS", "Licenciement pour faute lourde", False, True, False, True, True),
    ("END_FT", "Fin de contrat à durée déterminée", False, False, False, True, False),
    ("END_PROB", "Rupture pendant la période d'essai", False, False, False, False, False),
    ("RETIRE", "Départ à la retraite", True, False, True, True, False),
    ("DEATH", "Décès", False, False, True, True, False),
    ("AGREE", "Rupture d'un commun accord", False, False, True, True, False),
    ("ABANDON", "Abandon de poste", False, True, False, True, False),
    ("TRANSFER", "Mutation vers une autre entité", False, False, False, True, False),
]

# (code, name, protected) — protected: licenciement refusé pendant la suspension (RG17)
SUSPENSION_REASONS = [
    ("SICK", "Maladie", False),
    ("MATERNITY", "Congé de maternité", True),
    ("WORK_ACC", "Accident du travail ou maladie professionnelle", True),
    ("LAYOFF", "Mise à pied", False),
    ("NATIONAL", "Service national", False),
    ("UNPAID", "Congé sans solde", False),
    ("DETENTION", "Détention préventive", False),
]

# (code, name, has_expiry, confidential)
DOCUMENT_TYPES = [
    ("CNI", "Carte nationale d'identité", True, True),
    ("PASSPORT", "Passeport", True, True),
    ("BIRTH", "Acte de naissance", False, True),
    ("DIPLOMA", "Diplôme", False, False),
    ("CV", "Curriculum vitae", False, False),
    ("RECORD", "Extrait de casier judiciaire", True, True),
    ("MEDICAL", "Certificat médical d'aptitude", True, True),
    ("RIB", "Relevé d'identité bancaire", False, True),
    ("PHOTO", "Photo d'identité", False, False),
    ("WORK_PERMIT", "Autorisation de travail (étranger)", True, True),
    ("PARENTAL", "Autorisation parentale (mineur)", False, True),
    ("CONTRACT", "Contrat signé", False, False),
    ("MARRIAGE", "Acte de mariage", False, True),
]

# (document type, employee type or "", contract type or "", foreigners only, minors only, blocking)
DOCUMENT_REQUIREMENTS = [
    ("CNI", "", "", False, False, True),
    ("BIRTH", "", "", False, False, False),
    ("RECORD", "", "", False, False, False),
    ("MEDICAL", "", "", False, False, False),
    ("RIB", "", "", False, False, False),
    ("PASSPORT", "", "", True, False, True),
    ("WORK_PERMIT", "", "", True, False, True),
    ("PARENTAL", "", "", False, True, True),
]

# (code, name, kind, [(item code, label, due days)])
CHECKLISTS = [
    ("ONBOARD", "Accueil d'un nouvel employé", "onboarding", [
        ("social_declaration", "Déclarer l'embauche à la CNPS", 8),
        ("medical", "Visite médicale d'embauche", 30),
        ("equipment", "Remettre le matériel et les accès", 1),
        ("welcome", "Présenter l'équipe et le règlement intérieur", 1),
    ]),
    ("OFFBOARD", "Départ d'un employé", "offboarding", [
        ("equipment_back", "Récupérer le matériel et les badges", 0),
        ("account", "Désactiver les accès informatiques", 0),
        ("certificate", "Remettre le certificat de travail", 0),
        ("final_pay", "Transmettre le solde de tout compte à la paie", 0),
    ]),
]

# DSMO (déclaration statistique des mouvements de main-d'œuvre) — VERIFY format officiel
DSMO_COLUMNS = ["categorie", "sexe", "nationalite", "effectif_debut", "entrees", "sorties", "effectif_fin"]
