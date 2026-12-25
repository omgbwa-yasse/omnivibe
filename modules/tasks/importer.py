"""What module 12 accepts from the import assistant (module 123). Rows go through create_task."""
from __future__ import annotations

from django.utils.translation import gettext_lazy as _l

from omni.imports import Column, Importer, choice, parse_date

from . import permissions as perms
from .services.task import create_task

PRIORITIES = {"basse": "low", "faible": "low", "low": "low", "normale": "normal", "normal": "normal",
              "moyenne": "normal", "haute": "high", "high": "high", "urgente": "high", "elevee": "high"}


def create_row(*, actor, entity_id: int, row: dict, context: dict) -> str:
    task = create_task(actor=actor, entity_id=entity_id, title=row.get("title", ""),
                       description=row.get("description", ""),
                       priority=choice(row.get("priority", ""), PRIORITIES, default="normal", field_name="priority"),
                       due_on=parse_date(row.get("due_on", ""), field_name="due_on"))
    return task.title


IMPORTER = Importer(
    code="tasks", module="tasks", label=_l("Tasks"), permission=perms.ADD, create=create_row,
    fields=[
        Column("title", _l("Title"), required=True, aliases=("titre", "tache", "intitule", "libelle")),
        Column("description", _l("Description"), aliases=("details", "commentaire")),
        Column("priority", _l("Priority"), aliases=("priorite",), help=_l("Low, normal or high.")),
        Column("due_on", _l("Due date"), aliases=("echeance", "date limite", "pour le"),
               help=_l("DD/MM/YYYY.")),
    ],
    example=[{"Titre": "Préparer le budget 2027", "Priorité": "Haute", "Échéance": "15/12/2026"}],
)
