"""Idempotent defaults of module 16 (T11): circuit categories and the working calendar."""

from omni.vertical import seed

from .models import WorkCalendar, WorkflowCategory

CATEGORIES = [("purchase", "Achats et dépenses", 1), ("hr", "Ressources humaines", 2), ("mail", "Courrier", 3),
              ("documents", "Documents et signatures", 4), ("it", "Informatique", 5), ("other", "Autres", 9)]


def install(entity) -> int:
    n = seed(WorkflowCategory, entity, [{"code": c, "name": n, "order": o} for c, n, o in CATEGORIES])
    if not WorkCalendar.objects.filter(entity=entity).exists():
        WorkCalendar.objects.create(entity=entity, name="Calendrier principal", weekend_days="5,6", is_default=True)
        n += 1
    return n
