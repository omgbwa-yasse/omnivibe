"""Default metadata referentials, taken strictly from Shelve (seed/RecordsSeeder.java): domains of values
(types of folders, types of documents, supports, confidentiality, languages, levels, statuses), the 27 ISAD(G)
descriptive fields attached to every type (group « Description ISAD(G) »), the base types Fonds / Dossier / Pièce,
and examples of structural metadata (personnel file, public contract, birth certificate).

Idempotent: get_or_create on codes, never overwrites a customization; returns the counts of created objects."""
from __future__ import annotations

from django.db import transaction

from .models import DomainValue, MetadataField, RecordType, TypeField, ValueDomain

ISADG = "Description ISAD(G)"
STRUCTURE = "Métadonnées de structure"

# code, libellé, type (Shelve: textarea → long_text), ordre — identical to RecordsSeeder.SYSTEM_METADATA.
SYSTEM_METADATA = [
    ("biographical_history", "Notice biographique", "long_text", 10),
    ("archival_history", "Historique de conservation", "long_text", 20),
    ("acquisition_source", "Source d'acquisition", "long_text", 30),
    ("content", "Contenu", "long_text", 40),
    ("appraisal", "Évaluation", "long_text", 50),
    ("accrual", "Accroissement", "long_text", 60),
    ("arrangement", "Classement", "long_text", 70),
    ("access_conditions", "Conditions d'accès", "text", 80),
    ("reproduction_conditions", "Conditions de reproduction", "text", 90),
    ("language_material", "Langue du document", "text", 100),
    ("characteristic", "Caractéristiques", "text", 110),
    ("finding_aids", "Instruments de recherche", "text", 120),
    ("location_original", "Conservation des originaux", "text", 130),
    ("location_copy", "Conservation des copies", "text", 140),
    ("related_unit", "Unités de description apparentées", "text", 150),
    ("publication_note", "Note de publication", "long_text", 160),
    ("note", "Note", "long_text", 170),
    ("archivist_note", "Note de l'archiviste", "long_text", 180),
    ("rule_convention", "Règles et conventions", "text", 190),
    ("extent", "Importance matérielle", "text", 200),
    ("category_precision", "Précision de catégorie", "text", 210),
    ("table_of_contents", "Table des matières", "long_text", 220),
    ("quantity", "Quantité", "text", 230),
    ("dimension", "Dimension", "text", 240),
    ("publisher", "Éditeur", "text", 250),
    ("sort_value", "Valeur de tri", "text", 260),
    ("geographic_scope", "Couverture géographique", "long_text", 270),
]

DOMAINS = {
    "SUPPORT_TYPES": ("Types de supports", "Supports documentaires (papier, numérique…)", [
        ("PAPIER", "Papier", "Document sur support papier"),
        ("NUMERIQUE", "Numérique", "Document né numérique sans support physique spécifique"),
        ("MICROFILM", "Microfilm", "Document reproduit sur microfilm"),
        ("PHOTOGRAPHIE", "Photographie", "Support photographique (négatif, diapositive, tirage)"),
        ("BANDE_MAGNETIQUE", "Bande magnétique", "Enregistrement sur bande magnétique (audio ou vidéo)"),
        ("DISQUE_OPTIQUE", "Disque optique", "Support de type CD, DVD, Blu-ray"),
        ("CARTE_ET_PLAN", "Carte et plan", "Document cartographique"),
        ("PARCHEMIN", "Parchemin", "Document sur parchemin"),
        ("OBJET", "Objet", "Objet physique conservé comme archive"),
    ]),
    "CONFIDENTIALITY": ("Niveaux de confidentialité", "Confidentialité d'une notice", [
        ("PUB", "Public", ""), ("INT", "Interne", ""), ("RES", "Restreint", ""), ("CON", "Confidentiel", ""),
        ("SEC", "Secret", ""),
    ]),
    "LANGUAGES": ("Langues", "Langue des documents", [
        ("fr", "Français", ""), ("en", "Anglais", ""), ("es", "Espagnol", ""), ("de", "Allemand", ""),
        ("pt", "Portugais", ""), ("ar", "Arabe", ""), ("la", "Latin", ""),
    ]),
    "RECORD_LEVELS": ("Niveaux de description", "Niveaux ISAD(G)", [
        ("FONDS", "Fonds", "Ensemble de documents constitué de façon organique par un producteur"),
        ("SOUS_FONDS", "Sous-fonds", "Division organique d'un fonds"),
        ("SERIE", "Série", "Division d'un fonds suivant l'organisation du producteur ou un classement thématique"),
        ("SOUS_SERIE", "Sous-série", "Division d'une série"),
        ("DOSSIER", "Dossier", "Ensemble de documents regroupés pour leur utilisation courante"),
        ("PIECE", "Pièce", "Plus petite unité archivistique indivisible"),
    ]),
    "RECORD_STATUS": ("Statuts des notices", "Cycle de rédaction d'une notice", [
        ("BROUILLON", "Brouillon", "Notice en cours de rédaction, non publiée"),
        ("VALIDATION", "Validation", "Notice en attente de validation"),
        ("PUBLIE", "Publié", "Notice validée et publiée"),
        ("ARCHIVE", "Archivé", "Notice archivée, visible mais non modifiable"),
        ("SUPPRIME", "Supprimé", "Notice supprimée logiquement"),
    ]),
    # Omni examples (structural metadata).
    "CONTRACT_PARTY_ROLES": ("Rôles des parties contractantes", "Rôle d'une partie au marché", [
        ("MAITRE_OUVRAGE", "Maître d'ouvrage", ""), ("TITULAIRE", "Titulaire", ""),
        ("MAITRE_OEUVRE", "Maître d'œuvre", ""), ("SOUS_TRAITANT", "Sous-traitant", ""),
    ]),
    "SEX": ("Sexe", "", [("M", "Masculin", ""), ("F", "Féminin", "")]),
}

# Base types of Shelve (code, préfixe, nom, description, dossier ?) then Omni examples with their structure.
TYPES = [
    ("FONDS", "FDS", "Fonds", "Niveau supérieur ISAD(G)", True, []),
    ("PAPER_FOLDER", "DOS", "Dossier", "Dossier physique ou numérique (série, dossier, sous-dossier)", True, []),
    ("PAPER_RECORD", "PCE", "Pièce / document", "Notice de niveau pièce", False, []),
    ("PERSONNEL_FILE", "DP", "Dossier du personnel", "Dossier individuel d'un agent", True, [
        ("matricule", "Matricule", "text", True), ("nom_agent", "Nom et prénoms de l'agent", "text", True),
        ("intitule_poste", "Intitulé du poste", "text", False), ("date_prise_service", "Date de prise de service",
                                                                    "date", False),
        ("sexe", "Sexe", "list:SEX", False),
    ]),
    ("PUBLIC_CONTRACT", "MP", "Dossier de marché", "Dossier d'un marché public", True, [
        ("numero_marche", "Numéro du marché", "text", True), ("objet_marche", "Objet du marché", "long_text", True),
        ("parties_contractantes", "Parties contractantes", "long_text", True),
        ("role_partie", "Rôle de la partie principale", "list:CONTRACT_PARTY_ROLES", False),
        ("montant_marche", "Montant du marché", "decimal", False), ("date_signature", "Date de signature", "date",
                                                                    False),
    ]),
    ("BIRTH_CERTIFICATE", "AN", "Acte de naissance", "Acte d'état civil", False, [
        ("nom_enfant", "Nom de l'enfant", "text", True), ("date_naissance", "Date de naissance", "date", True),
        ("lieu_naissance", "Lieu de naissance", "text", True), ("sexe", "Sexe", "list:SEX", False),
        ("nom_pere", "Nom du père", "text", False), ("nom_mere", "Nom de la mère", "text", False),
        ("numero_acte", "Numéro de l'acte", "text", True),
    ]),
]


def sync_type_value(t: RecordType) -> None:
    """Each type is a value of its domain FOLDER_TYPES / DOCUMENT_TYPES (Shelve, Constellio alignment)."""
    code = "FOLDER_TYPES" if t.kind == RecordType.Kind.FOLDER else "DOCUMENT_TYPES"
    domain = ValueDomain.objects.filter(entity_id=t.entity_id, code=code).first()
    if domain is None:
        return
    if t.domain_id != domain.pk:
        RecordType.objects.filter(pk=t.pk).update(domain=domain)
    DomainValue.objects.update_or_create(domain=domain, code=t.code.upper(), defaults={
        "label": t.name, "description": f"Type de {'dossier' if t.kind == 'folder' else 'document'}",
        "order": t.order, "is_active": t.is_active})


@transaction.atomic
def ensure_defaults(entity_id: int) -> dict:
    n = {"domains": 0, "values": 0, "fields": 0, "types": 0}

    def domain(code: str, name: str, description: str) -> ValueDomain:
        d, created = ValueDomain.objects.get_or_create(
            entity_id=entity_id, code=code,
            defaults={"name": name, "description": description, "is_system": True})
        n["domains"] += created
        return d

    domain("FOLDER_TYPES", "Types de dossiers", "Domaine de valeurs des types de dossiers")
    domain("DOCUMENT_TYPES", "Types de documents", "Domaine de valeurs des types de documents")
    domains = {}
    for code, (name, description, values) in DOMAINS.items():
        d = domains[code] = domain(code, name, description)
        for i, (vcode, label, vdesc) in enumerate(values, 1):
            _v, created = DomainValue.objects.get_or_create(domain=d, code=vcode, defaults={
                "label": label, "description": vdesc, "order": i})
            n["values"] += created

    def field(code, name, data_type, order, system=False) -> MetadataField:
        dom = None
        if data_type.startswith("list:"):
            dom, data_type = domains[data_type[5:]], "list"
        f, created = MetadataField.objects.get_or_create(entity_id=entity_id, code=code, defaults={
            "name": name, "data_type": data_type, "domain": dom, "is_system": system, "order": order})
        n["fields"] += created
        return f

    isadg = [field(c, name, t, o, system=True) for c, name, t, o in SYSTEM_METADATA]
    for i, (code, prefix, name, description, folder, structure) in enumerate(TYPES, 1):
        t, created = RecordType.objects.get_or_create(entity_id=entity_id, code=code, defaults={
            "kind": RecordType.Kind.FOLDER if folder else RecordType.Kind.DOCUMENT, "name": name,
            "description": description, "code_prefix": prefix, "order": i, "is_system": i <= 3})
        n["types"] += created
        if created:
            for j, (fcode, fname, ftype, required) in enumerate(structure):
                TypeField.objects.get_or_create(record_type=t, field=field(fcode, fname, ftype, 1000 + j), defaults={
                    "mandatory": required, "group": STRUCTURE, "order": j})
        for f in isadg:  # every system field, optional and visible, on every type
            TypeField.objects.get_or_create(record_type=t, field=f, defaults={"group": ISADG, "order": 100 + f.order})
        sync_type_value(t)
    return n
