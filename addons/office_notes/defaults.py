"""Idempotent note templates (T11)."""
from modules.office.models import Template
from modules.office.richtext import from_markdown
from omni.vertical import seed

ROWS = [
    ("note-meeting", "Compte rendu rapide", "Points vus, décisions, suites", 10,
     "## Présents\n\n## Points vus\n\n- \n\n## Décisions\n\n- \n\n## À faire\n\n- [ ] "),
    ("note-todo", "Liste à cocher", "Une liste de choses à faire", 11, "- [ ] Première tâche\n- [ ] Deuxième tâche"),
    ("note-ideas", "Boîte à idées", "Idées à trier plus tard", 12, "## Idées\n\n- \n\n## À creuser\n\n- "),
]


def install(entity) -> int:
    return seed(Template, entity, [{"code": c, "name": n, "kind": "note", "description": d, "order": o,
                                    "content": from_markdown(md)} for c, n, d, o, md in ROWS])
