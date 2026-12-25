"""Rights, scope, activity and notifications shared by the services of module 34."""
from __future__ import annotations

from django.db.models import Q
from django.utils import timezone

from omni.core.activation import ensure_enabled, is_enabled
from omni.core.models import Grant
from omni.core.permissions import PermissionDenied, has_perm

from .. import events
from .. import permissions as perms
from ..models import Application, Candidate, Opening


def actor_or_none(actor):
    return actor if getattr(actor, "pk", None) else None


def can(actor, permission: str, entity_id: int, unit_id: int | None = None) -> bool:
    if actor is None:
        return True                                      # scheduled tasks
    if getattr(actor, "is_superuser", False):
        return True
    return has_perm(actor, permission, entity_id=entity_id, unit_id=unit_id)


def require(actor, permission: str, entity_id: int, unit_id: int | None = None) -> None:
    ensure_enabled("recruitment", entity_id)
    if not can(actor, permission, entity_id, unit_id):
        raise PermissionDenied(permission)


def has_any(actor, permission: str, entity_id: int) -> bool:
    """`permission` somewhere in the entity (entity or unit grant)."""
    if actor is None or getattr(actor, "is_superuser", False):
        return True
    from omni.core.permissions import scopes
    if not is_enabled("recruitment", entity_id):
        return False
    return any(sc.entity_id == entity_id and not sc.deny for sc in scopes(actor, permission))


def is_recruiter(actor, entity_id: int) -> bool:
    return can(actor, perms.MANAGE, entity_id)


def on_panel(actor, opening: Opening) -> bool:
    uid = getattr(actor, "pk", None)
    if not uid:
        return False
    return opening.panel.filter(pk=uid).exists() or opening.applications.filter(
        interviews__panelists__user_id=uid).exists()


def can_see_opening(actor, opening: Opening) -> bool:
    """Recruiter of the entity, recruiter of the opening, jury member, or manager of its unit (§ 2.7)."""
    if actor is None or is_recruiter(actor, opening.entity_id) or can(actor, perms.VIEW, opening.entity_id):
        return True
    uid = getattr(actor, "pk", None)
    return bool(opening.recruiter_id == uid or on_panel(actor, opening)
                or can(actor, perms.REQUEST, opening.entity_id, opening.unit_id))


def require_opening(actor, opening: Opening) -> None:
    ensure_enabled("recruitment", opening.entity_id)
    if not can_see_opening(actor, opening):
        raise PermissionDenied(perms.VIEW)


def can_manage_opening(actor, opening: Opening) -> bool:
    return actor is None or is_recruiter(actor, opening.entity_id) or (
        opening.recruiter_id and opening.recruiter_id == getattr(actor, "pk", None))


def require_manage(actor, opening: Opening) -> None:
    ensure_enabled("recruitment", opening.entity_id)
    if not can_manage_opening(actor, opening):
        raise PermissionDenied(perms.MANAGE)


def visible_openings(actor, entity_id: int):
    qs = Opening.objects.filter(entity_id=entity_id)
    if actor is None or is_recruiter(actor, entity_id) or can(actor, perms.VIEW, entity_id):
        return qs
    from omni.core.permissions import scopes
    units = [sc.unit_id for sc in scopes(actor, perms.REQUEST) if sc.entity_id == entity_id and not sc.deny]
    uid = actor.pk
    return qs.filter(Q(recruiter_id=uid) | Q(panel=uid) | Q(unit_id__in=[u for u in units if u])
                     | Q(applications__interviews__panelists__user_id=uid)).distinct()


def touch(candidate: Candidate) -> None:
    """RG05 — any activity restarts the retention period."""
    Candidate.objects.filter(pk=candidate.pk).update(last_activity_at=timezone.now())


def holders(entity_id: int, permission: str) -> set[int]:
    from omni.core.models import Assignment
    positions = Grant.objects.filter(permission=permission, deny=False,
                                     position__unit__entity_id=entity_id).values("position_id")
    return set(Assignment.objects.filter(position_id__in=positions).values_list("user_id", flat=True))


def recruiters(opening: Opening) -> set[int]:
    return {opening.recruiter_id} if opening.recruiter_id else holders(opening.entity_id, perms.MANAGE)


def notify(code: str, *, entity_id: int, title: str, recipients: set[int], link: str = "/recruitment", actor=None,
           **extra) -> None:
    """N01–N07: one `recruitment.alert` event, delivered by module 5 when installed."""
    recipients = {r for r in recipients if r and r != getattr(actor, "pk", None)}
    if recipients:
        events.emit(events.ALERT, code=code, title=title, recipient_ids=sorted(recipients), link=link,
                    entity_id=entity_id, **extra)


def application_for(actor, pk) -> Application:
    a = Application.objects.select_related("opening", "candidate", "stage").get(pk=pk)
    require_opening(actor, a.opening)
    return a
