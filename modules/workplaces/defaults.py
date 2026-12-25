"""Idempotent defaults of module 137 (T11): space categories and templates."""

from omni.vertical import seed

from .models import WorkplaceCategory, WorkplaceTemplate

CATEGORIES = [("project", "Projet", "folder-kanban", "#3b82f6", 1), ("team", "Équipe", "users", "#10b981", 2),
              ("committee", "Comité", "landmark", "#8b5cf6", 3), ("partners", "Partenaires", "handshake", "#f59e0b", 4),
              ("training", "Formation", "graduation-cap", "#ef4444", 5)]
TEMPLATES = [
    ("project", "Projet", "project", ["Cadrage", "Comptes rendus", "Livrables", "Livrables/Version finale"],
     "contributor", 1),
    ("committee", "Comité", "committee", ["Ordres du jour", "Procès-verbaux", "Dossiers des séances"], "viewer", 2),
    ("team", "Équipe", "team", ["Procédures", "Planning", "Partage"], "contributor", 3),
]


def install(entity) -> int:
    n = seed(WorkplaceCategory, entity, [{"code": c, "name": nm, "icon": i, "color": col, "order": o}
                                         for c, nm, i, col, o in CATEGORIES])
    cats = {c.code: c for c in WorkplaceCategory.objects.filter(entity=entity)}
    n += seed(WorkplaceTemplate, entity, [{"code": c, "name": nm, "category": cats.get(cat), "folders": f,
                                           "default_role": role, "order": o} for c, nm, cat, f, role, o in TEMPLATES])
    return n
