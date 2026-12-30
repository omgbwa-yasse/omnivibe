"""Idempotent PowerPoint templates (T11)."""
from modules.office.models import Template
from omni.vertical import seed

from .deck import from_markdown

ROWS = [
    ("slides-project", "Présentation de projet", "Contexte, objectifs, calendrier, budget, décisions", 40, "clear",
     "# Nom du projet\n\nAuteur, date\n\n## Contexte\n\n- \n\n## Objectifs\n\n- \n\n## Calendrier\n\n"
     "| Étape | Responsable | Échéance |\n| --- | --- | --- |\n|  |  |  |\n\n## Budget\n\n- \n\n"
     "## Décisions attendues\n\n1. "),
    ("slides-company", "Présentation de l'entreprise", "Qui nous sommes, services, références, contact", 41, "forest",
     "# Nom de l'entreprise\n\nCe que nous faisons, en une phrase\n\n## Qui nous sommes\n\n- \n\n"
     "## Nos services\n\n- \n\n"
     "## Nos références\n\n- \n\n## Nous contacter\n\n- "),
    ("slides-training", "Support de formation", "Objectifs, plan, contenu, exercice, synthèse", 42, "night",
     "# Titre de la formation\n\nFormateur, date\n\n## Objectifs\n\n- \n\n## Plan\n\n1. \n\n## Contenu\n\n- \n\n"
     "## Exercice\n\n- \n\n## À retenir\n\n- "),
]


def install(entity) -> int:
    return seed(Template, entity, [{"code": c, "name": n, "kind": "slides", "description": d, "order": o,
                                    "content": {**from_markdown(md), "theme": t}} for c, n, d, o, t, md in ROWS])
