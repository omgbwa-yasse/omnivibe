"""Idempotent defaults of module 138 (T11): tags."""

from omni.vertical import seed

from .models import EmailTag

TAGS = [("important", "Important", "#ef4444", 1), ("to_do", "À traiter", "#f59e0b", 2),
        ("waiting", "En attente", "#3b82f6", 3), ("done", "Traité", "#10b981", 4)]


def install(entity) -> int:
    return seed(EmailTag, entity, [{"code": c, "name": n, "color": col, "order": o} for c, n, col, o in TAGS])
