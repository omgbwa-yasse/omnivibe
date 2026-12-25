from __future__ import annotations

from django.core.exceptions import PermissionDenied, ValidationError
from django.utils import timezone

from modules.projects import permissions as P
from modules.projects.models import Project
from omni.core.permissions import has_perm
from omni.core.settings import get_setting

from .models import Item

NAME = "projects_raid"


def critical(entity_id: int) -> int:
    return int(get_setting(NAME, "critical_score", entity=entity_id) or 15)


def can_edit(user, project: Project) -> bool:
    return (
        project.manager_id == user.pk
        or has_perm(user, P.CHANGE, entity_id=project.entity_id)
        or project.members.filter(user=user).exclude(role="observer").exists()
    )


def save(*, user, project: Project, item: Item | None = None, **f) -> Item:
    if not can_edit(user, project):
        raise PermissionDenied(P.CHANGE)
    item = item or Item(project=project)
    errors = {}
    for k in ("title", "description", "response"):
        if k in f:
            setattr(item, k, str(f[k] or "").strip())
    if not item.title:
        errors["title"] = ["Donnez un intitulé."]
    if "kind" in f:
        item.kind = f["kind"] if f["kind"] in Item.Kind.values else item.kind
    for k in ("probability", "impact"):
        if k in f:
            try:
                v = int(f[k])
                assert 1 <= v <= 5
                setattr(item, k, v)
            except (TypeError, ValueError, AssertionError):
                errors[k] = ["Valeur de 1 à 5."]
    if item.kind == Item.Kind.ISSUE:
        item.probability = 5  # an issue has already happened
    if "owner_id" in f:
        item.owner_id = int(f["owner_id"]) if f["owner_id"] else None
    if "due_date" in f:
        item.due_date = f["due_date"] or None
    if "status" in f and f["status"] in Item.Status.values:
        item.status = f["status"]
        item.closed_at = timezone.now() if item.status == Item.Status.CLOSED else None
    if errors:
        raise ValidationError(errors)
    item.save()
    return item


def open_items(project: Project):
    return project.raid_items.exclude(status=Item.Status.CLOSED)


def exposure(project: Project) -> dict:
    """Open risks and issues, and how many are critical — used by the portfolio health."""
    items = list(open_items(project))
    limit = critical(project.entity_id)
    return {
        "open": len(items),
        "critical": sum(1 for i in items if i.score >= limit),
        "issues": sum(1 for i in items if i.kind == Item.Kind.ISSUE),
    }
