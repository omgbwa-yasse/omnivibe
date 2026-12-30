"""Idempotent Word templates (T11)."""
from modules.office.models import Template
from modules.office.richtext import from_markdown
from omni.vertical import seed

PAGE = {"size": "A4", "orientation": "portrait", "margin": 25, "header": "", "footer": ""}
ROWS = [
    ("word-letter", "Lettre", "Expéditeur, destinataire, objet, formule de politesse", 20,
     "Nom de l'expéditeur\n\nAdresse\n\nVille, le \n\nÀ l'attention de \n\n**Objet :** \n\nMadame, Monsieur,\n\n"
     "Votre texte.\n\nVeuillez agréer, Madame, Monsieur, l'expression de mes salutations distinguées.\n\nSignature"),
    ("word-report", "Rapport", "Résumé, contexte, analyse, recommandations", 21,
     "# Titre du rapport\n\nAuteur, date\n\n## Résumé\n\nL'essentiel en quelques lignes.\n\n## Contexte\n\n"
     "## Analyse\n\n| Constat | Conséquence | Action |\n| --- | --- | --- |\n|  |  |  |\n\n## Recommandations\n\n1. "),
    ("word-minutes", "Procès-verbal de réunion", "Présents, ordre du jour, décisions, signatures", 22,
     "# Procès-verbal de réunion\n\n**Date :** \n\n**Lieu :** \n\n## Présents\n\n- \n\n## Ordre du jour\n\n1. \n\n"
     "## Décisions\n\n| Décision | Responsable | Échéance |\n| --- | --- | --- |\n|  |  |  |\n\n"
     "Le président de séance\n\nLe secrétaire"),
]


def install(entity) -> int:
    return seed(Template, entity, [{"code": c, "name": n, "kind": "word", "description": d, "order": o,
                                    "content": {**from_markdown(md), "page": PAGE}} for c, n, d, o, md in ROWS])
