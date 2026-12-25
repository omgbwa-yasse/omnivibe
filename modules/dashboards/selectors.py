"""Reads of module 37: which dashboards a user sees (F05), and what he may do with them (RG03)."""
from __future__ import annotations

from django.db.models import Q, QuerySet
from django.utils import timezone

from omni.core.models import Assignment, Unit
from omni.core.permissions import has_perm, scopes

from . import permissions as perms
from .models import Dashboard


def uses(user, entity_id: int) -> bool:
    """Holds dashboards.use somewhere in the entity (any unit scope)."""
    if getattr(user, "is_superuser", False):
        return has_perm(user, perms.USE, entity_id=entity_id)
    granted = [s for s in scopes(user, perms.USE) if s.entity_id == entity_id]
    return any(not s.deny for s in granted) and not any(s.deny and s.unit_id is None for s in granted)


def user_units(user, entity_id: int) -> set[int]:
    """Units of the user's current positions in the entity, with their ancestors (a dashboard shared with
    a unit is seen by its sub-units)."""
    today = timezone.localdate()
    ids = set(Assignment.objects.filter(user_id=user.pk, starts_on__lte=today, position__unit__entity_id=entity_id)
              .filter(Q(ends_on__isnull=True) | Q(ends_on__gte=today))
              .values_list("position__unit_id", flat=True))
    parents = dict(Unit.objects.filter(entity_id=entity_id).values_list("id", "parent_id"))
    out = set()
    for uid in ids:
        while uid and uid not in out:
            out.add(uid)
            uid = parents.get(uid)
    return out


def visible_dashboards(user, entity_id: int, *, archived: bool = False) -> QuerySet[Dashboard]:
    qs = Dashboard.objects.filter(entity_id=entity_id, archived_at__isnull=not archived)
    if not uses(user, entity_id):
        return qs.none()
    return qs.filter(Q(owner_id=user.pk) | Q(visibility=Dashboard.Visibility.ENTITY)
                     | Q(visibility=Dashboard.Visibility.UNIT, unit_id__in=user_units(user, entity_id)))


def can_see(user, dashboard: Dashboard) -> bool:
    return visible_dashboards(user, dashboard.entity_id, archived=dashboard.archived_at is not None) \
        .filter(pk=dashboard.pk).exists()


def can_edit(user, dashboard: Dashboard) -> bool:
    """RG03."""
    if dashboard.owner_id == user.pk and uses(user, dashboard.entity_id):
        return True
    return dashboard.is_shared and has_perm(user, perms.MANAGE_SHARED, entity_id=dashboard.entity_id)


def allowed_actions(user, d: Dashboard) -> list[str]:
    if not can_edit(user, d):
        return ["copy"] if d.archived_at is None else []
    if d.archived_at:
        return ["restore"] + (["delete"] if not d.is_shared and d.owner_id == user.pk else [])
    acts = ["edit", "copy", "archive"]
    if has_perm(user, perms.SHARE, entity_id=d.entity_id):
        acts.append("share")
    if not d.is_shared and d.owner_id == user.pk:
        acts.append("delete")
    return acts


def home(user, entity_id: int) -> Dashboard | None:
    """F06 — personal default, then entity default, then the first visible dashboard."""
    from .models import DashboardPreference
    qs = visible_dashboards(user, entity_id)
    pref = DashboardPreference.objects.filter(user_id=user.pk, entity_id=entity_id).first()
    if pref and qs.filter(pk=pref.dashboard_id).exists():
        return pref.dashboard
    return qs.filter(is_entity_default=True).first() or qs.filter(owner_id=user.pk).first() or qs.first()
