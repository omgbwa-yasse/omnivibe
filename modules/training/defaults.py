"""F23 — idempotent defaults (T11): scale, families, categories, evaluation forms, example qualification types.

`get_or_create` by code; never overwrites a customisation. Example qualification types are delivered
inactive and marked `verify` (validity to be confirmed, 01b § 7). Returns only the non-zero counters.
"""
from __future__ import annotations

from collections import Counter

from django.db import transaction

from .models import (
    CourseCategory,
    EvaluationForm,
    EvaluationQuestion,
    QualificationType,
    SkillFamily,
    SkillLevel,
    SkillScale,
)

LEVELS = [(1, "Notions", "Connaît les principes"), (2, "Pratique", "Applique avec aide"),
          (3, "Maîtrise", "Applique en autonomie"), (4, "Expert", "Transmet et fait évoluer")]
FAMILIES = [("TECH", "Technique"), ("MGT", "Managériale"), ("SAFETY", "Sécurité"), ("LANG", "Langues"),
            ("SOFT", "Comportementale")]
CATEGORIES = [("METIER", "Métier", "#2563eb"), ("SECU", "Sécurité et réglementaire", "#dc2626"),
              ("MGT", "Management", "#7c3aed"), ("NUM", "Bureautique et numérique", "#0891b2"),
              ("LANG", "Langues", "#16a34a"), ("INTEG", "Intégration", "#ca8a04")]
FORMS = {
    ("STANDARD", "Évaluation à chaud standard", "reaction"): [
        ("objectives", "Les objectifs annoncés ont été atteints", "score"),
        ("content", "Le contenu était adapté", "score"),
        ("trainer", "L'animation était de qualité", "score"),
        ("organisation", "L'organisation matérielle était satisfaisante", "score"),
        ("usefulness", "La formation sera utile dans mon poste", "score"),
        ("comment", "Commentaire libre", "text"),
    ],
    ("TRANSFER", "Évaluation à froid (transfert)", "follow_up"): [
        ("practice", "Les acquis sont mis en pratique", "score"),
        ("impact", "Effet constaté sur le poste", "score"),
        ("comment", "Commentaire", "text"),
    ],
}
QUALIFICATIONS = [("SST", "Sauveteur secouriste du travail", 24), ("ELEC", "Habilitation électrique", 36),
                  ("HAUTEUR", "Travail en hauteur", 36), ("ENGINS", "Conduite d'engins", 60)]


@transaction.atomic
def install(entity_id: int) -> dict[str, int]:
    n: Counter = Counter()
    sys = {"is_system": True}
    scale, created = SkillScale.objects.get_or_create(entity_id=entity_id, code="STD4",
                                                      defaults={"name": "Standard 4 niveaux", **sys})
    n["scales"] += created
    for rank, name, desc in LEVELS:
        _l, c = SkillLevel.objects.get_or_create(scale=scale, rank=rank, defaults={"name": name, "description": desc})
        n["levels"] += c
    for i, (code, name) in enumerate(FAMILIES):
        _f, c = SkillFamily.objects.get_or_create(entity_id=entity_id, code=code,
                                                  defaults={"name": name, "scale": scale, "order": i, **sys})
        n["families"] += c
    for i, (code, name, color) in enumerate(CATEGORIES):
        _c, c = CourseCategory.objects.get_or_create(entity_id=entity_id, code=code,
                                                     defaults={"name": name, "color": color, "order": i, **sys})
        n["categories"] += c
    for (code, name, kind), questions in FORMS.items():
        form, c = EvaluationForm.objects.get_or_create(entity_id=entity_id, code=code,
                                                       defaults={"name": name, "kind": kind, **sys})
        n["forms"] += c
        for i, (qcode, text, qkind) in enumerate(questions):
            _q, c = EvaluationQuestion.objects.get_or_create(form=form, code=qcode,
                                                             defaults={"text": text, "kind": qkind, "order": i})
            n["questions"] += c
    for i, (code, name, months) in enumerate(QUALIFICATIONS):
        _t, c = QualificationType.objects.get_or_create(
            entity_id=entity_id, code=code,
            defaults={"name": name, "validity_months": months, "is_active": False, "verify": True, "order": i,
                      "source": "Exemple Omni — durée à confirmer", **sys})
        n["qualification_types"] += c
    return {k: v for k, v in n.items() if v}
