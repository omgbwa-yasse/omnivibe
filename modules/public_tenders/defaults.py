"""Idempotent defaults of module 148 (T11). Rates and deadlines of Cameroon: decree 2018/366 of 20 June 2018, delivered
« to be checked »: the company confirms them against the texts in force and the tender file."""
import datetime as dt
from decimal import Decimal

from omni.vertical import seed

from .models import Criterion, LossReason, PieceType, PublicHoliday, RuleSet

CODE = "Décret n° 2018/366 du 20 juin 2018 portant Code des marchés publics du Cameroun"
RULES = [
    {"code": "CM", "name": "Cameroun (à vérifier)", "country": "CM", "order": 1, "source": (
        f"{CODE} : caution de soumission art. 90, cautionnement définitif art. 138 et 139, avance de démarrage art. "
        "160, pénalités art. 168 et 169, recours art. 170 à 175. Vérifiez les textes en vigueur et le dossier "
        "d'appel d'offres, qui priment sur ces valeurs."),
     "performance_min": Decimal("2"), "performance_max": Decimal("5")},
    {"code": "OTHER", "name": "Autre pays ou bailleur (à compléter)", "order": 2, "source": (
        "Valeurs de départ à remplacer par celles du dossier d'appel d'offres.")},
]
# Fixed dates only: the movable ones (Easter, Ascension, Muslim feasts) are added every year by the company.
HOLIDAYS = [(1, 1, "Jour de l'An"), (2, 11, "Fête de la Jeunesse"), (5, 1, "Fête du Travail"),
            (5, 20, "Fête nationale"), (8, 15, "Assomption"), (12, 25, "Noël")]
A, T, F = "admin", "technical", "financial"
PIECES = [  # code, name, envelope, category, mandatory, validity (months), days before, description
    ("submission_form", "Déclaration d'intention de soumissionner, datée et signée", A, "", True, None, 5, ""),
    ("power", "Pouvoir de la personne qui engage l'entreprise", A, "", True, None, 5, ""),
    ("group_agreement", "Accord de groupement notarié", A, "", False, None, 5, "En cas de groupement."),
    ("registration", "Registre du commerce (RCCM)", A, "", True, 3, 10, ""),
    ("taxpayer", "Attestation d'immatriculation fiscale", A, "", True, 3, 10, ""),
    ("location", "Plan de localisation", A, "", True, None, 5, ""),
    ("non_bankruptcy", "Attestation de non-faillite", A, "", True, 3, 10, "Délivrée par le tribunal."),
    ("tax_clearance", "Attestation de conformité fiscale", A, "", True, 3, 10, ""),
    ("social_clearance", "Attestation pour soumission de la CNPS", A, "", True, 3, 10, ""),
    ("non_exclusion", "Attestation de non-exclusion des marchés publics (ARMP)", A, "", True, 3, 10, ""),
    ("bank_domiciliation", "Attestation de domiciliation bancaire", A, "", True, 3, 10, ""),
    ("file_receipt", "Quittance d'achat du dossier d'appel d'offres", A, "", True, None, 7, ""),
    ("bid_bond", "Caution de soumission", A, "", True, None, 7,
     "Son absence à l'ouverture entraîne le rejet de l'offre."),
    ("categorisation", "Certificat de catégorisation", A, "works", False, 12, 10, "Si le dossier le demande."),
    ("references", "Références de l'entreprise avec leurs justificatifs", T, "", True, None, 5, ""),
    ("staff", "Personnel clé : CV, diplômes et attestations de disponibilité", T, "", True, None, 5, ""),
    ("method", "Méthodologie et planning d'exécution", T, "", True, None, 4, ""),
    ("equipment", "Liste du matériel et preuves de propriété ou de location", T, "works", True, None, 5, ""),
    ("site_visit", "Attestation de visite du site", T, "works", True, None, 7, ""),
    ("specifications", "Fiches techniques et prospectus du matériel proposé", T, "supplies", True, None, 5, ""),
    ("manufacturer", "Autorisation du fabricant", T, "supplies", False, None, 7, "Si le dossier la demande."),
    ("terms_signed", "Cahiers des clauses paraphés et signés", T, "", True, None, 4, ""),
    ("financial_capacity", "Capacité financière : chiffre d'affaires et accès au crédit", T, "", True, None, 5, ""),
    ("submission_letter", "Soumission timbrée, datée et signée", F, "", True, None, 3, ""),
    ("price_schedule", "Bordereau des prix unitaires", F, "", True, None, 3, ""),
    ("estimate", "Devis quantitatif et estimatif", F, "", True, None, 3, ""),
    ("breakdown", "Sous-détail des prix", F, "works", True, None, 3, ""),
]
CRITERIA = [
    ("eligibility", "Nous remplissons les conditions administratives", 3, True, "Agrément, catégorie, non-exclusion."),
    ("skills", "Nous savons faire : compétences et références", 3, True, ""),
    ("capacity", "Nous avons le personnel et le matériel à ces dates", 2, False, ""),
    ("deadline", "Le délai suffit pour préparer un bon dossier", 2, False, ""),
    ("cash", "Notre trésorerie supporte les cautions et les délais de paiement", 3, True, ""),
    ("margin", "La marge attendue est suffisante", 2, False, ""),
    ("competition", "Nos chances face aux concurrents sont bonnes", 2, False, ""),
    ("buyer", "L'acheteur est connu et paie correctement", 1, False, ""),
    ("strategy", "Ce marché sert notre stratégie", 1, False, ""),
]
LOSSES = [("price", "Prix trop élevé"), ("technical", "Note technique insuffisante"),
          ("admin", "Pièce administrative manquante ou non conforme"), ("late", "Offre hors délai"),
          ("bond", "Caution absente ou non conforme"), ("abnormal", "Offre jugée anormalement basse"),
          ("unsuccessful", "Appel d'offres déclaré infructueux"), ("other", "Autre motif")]


def install(entity) -> int:
    rules = RULES if (getattr(entity, "country", "") or "CM") == "CM" else RULES[1:]
    n = seed(RuleSet, entity, rules)
    n += seed(PieceType, entity, [
        {"code": c, "name": nm, "section": s, "category": cat, "mandatory": m, "validity_months": v, "days_before": d,
         "description": t, "order": i * 10}
        for i, (c, nm, s, cat, m, v, d, t) in enumerate(PIECES, 1)])
    n += seed(Criterion, entity, [{"code": c, "name": nm, "weight": w, "eliminatory": e, "description": t,
                                   "order": i} for i, (c, nm, w, e, t) in enumerate(CRITERIA, 1)])
    n += seed(LossReason, entity, [{"code": c, "name": nm, "order": i} for i, (c, nm) in enumerate(LOSSES, 1)])
    if len(rules) == 2:                                   # the year is not read when the date returns every year
        n += seed(PublicHoliday, entity, [{"name": nm, "date": dt.date(2027, m, d), "yearly": True}
                                          for m, d, nm in HOLIDAYS], key="name")
    return n
