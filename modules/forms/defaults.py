"""Idempotent defaults of module 143 (T11): categories and four ready-made draft forms."""

from omni.vertical import seed

from .models import Form, FormCategory, FormField

CATEGORIES = [
    ("contact", "Contact"),
    ("quote", "Demande de devis"),
    ("application", "Candidature"),
    ("registration", "Inscription"),
    ("survey", "Enquête de satisfaction"),
    ("booking", "Réservation"),
    ("complaint", "Réclamation"),
    ("other", "Autre"),
]

TEMPLATES = {
    "contact": (
        "Nous contacter",
        "contact",
        [
            ("nom", "Nom complet", "text", True, "name", []),
            ("email", "Email", "email", True, "email", []),
            ("telephone", "Téléphone", "phone", False, "phone", []),
            ("sujet", "Sujet", "select", True, "", ["Information", "Devis", "Partenariat", "Autre"]),
            ("message", "Message", "textarea", True, "notes", []),
        ],
    ),
    "devis": (
        "Demande de devis",
        "quote",
        [
            ("nom", "Nom complet", "text", True, "name", []),
            ("societe", "Société", "text", False, "company", []),
            ("email", "Email", "email", True, "email", []),
            ("telephone", "Téléphone", "phone", True, "phone", []),
            ("budget", "Budget estimé", "decimal", False, "expected_revenue", []),
            ("besoin", "Décrivez votre besoin", "textarea", True, "notes", []),
        ],
    ),
    "satisfaction": (
        "Enquête de satisfaction",
        "survey",
        [
            ("note", "Votre note globale", "rating", True, "", []),
            ("recommander", "Nous recommanderiez-vous ? (0 à 10)", "scale", True, "", []),
            ("points", "Ce que vous avez aimé", "checkboxes", False, "", ["Accueil", "Délais", "Prix", "Qualité"]),
            ("commentaire", "Commentaire", "textarea", False, "", []),
        ],
    ),
    "candidature": (
        "Candidature spontanée",
        "application",
        [
            ("nom", "Nom complet", "text", True, "name", []),
            ("email", "Email", "email", True, "email", []),
            ("telephone", "Téléphone", "phone", True, "phone", []),
            ("poste", "Poste souhaité", "text", True, "", []),
            ("cv", "Lien vers votre CV", "url", False, "", []),
            ("motivation", "Motivation", "textarea", True, "notes", []),
        ],
    ),
}


def install(entity) -> int:
    n = seed(FormCategory, entity, [{"code": c, "name": label} for c, label in CATEGORIES])
    eid = entity if isinstance(entity, int) else entity.pk
    for code, (name, cat, fields) in TEMPLATES.items():
        if Form.objects.filter(entity_id=eid, code=code).exists():
            continue
        form = Form.objects.create(
            entity_id=eid, code=code, name=name, category=FormCategory.objects.filter(entity_id=eid, code=cat).first()
        )
        for i, (key, label, kind, req, maps, opts) in enumerate(fields):
            FormField.objects.create(
                entity_id=eid,
                form=form,
                order=i,
                key=key,
                label=label,
                kind=kind,
                required=req,
                maps_to=maps,
                options=opts,
            )
        n += 1
    return n
