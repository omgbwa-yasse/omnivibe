"""Rights, scope, numbering and notifications shared by the services of module 128."""
from __future__ import annotations

from omni.core import sequences
from omni.core.activation import ensure_enabled, is_enabled
from omni.core.models import Entity, Grant
from omni.core.permissions import PermissionDenied, has_perm

from .. import events
from .. import permissions as perms
from ..settings import setting


def actor_or_none(actor):
    return actor if getattr(actor, "pk", None) else None


def can(actor, permission: str, entity_id: int) -> bool:
    if actor is None:
        return True                                      # scheduled tasks and event handlers
    if getattr(actor, "is_superuser", False):
        return True
    if not is_enabled("ohs", entity_id):
        return False
    if has_perm(actor, permission, entity_id=entity_id):
        return True
    if permission == perms.DECLARE:      # employees hold it on their unit: any grant in the entity counts
        from omni.core.permissions import scopes
        return any(sc.entity_id == entity_id and not sc.deny for sc in scopes(actor, permission))
    return False


def require(actor, permission: str, entity_id: int) -> None:
    ensure_enabled("ohs", entity_id)
    if not can(actor, permission, entity_id):
        raise PermissionDenied(permission)


def holders(entity_id: int, permission: str) -> set[int]:
    from omni.core.models import Assignment
    positions = Grant.objects.filter(permission=permission, deny=False,
                                     position__unit__entity_id=entity_id).values("position_id")
    return set(Assignment.objects.filter(position_id__in=positions).values_list("user_id", flat=True))


def managers(entity_id: int) -> set[int]:
    return holders(entity_id, perms.MANAGE)


def next_number(kind: str, entity_id: int, on) -> str:
    return sequences.next_number(name=f"ohs.{kind}", pattern=setting(f"numbering.{kind}_pattern", entity_id),
                                 entity=Entity.objects.get(pk=entity_id), on=on)


def notify(code: str, *, entity_id: int, title: str, recipients: set[int], link: str = "/ohs", actor=None,
           **extra) -> None:
    """N01–N07: one `ohs.alert` event, delivered by module 5 when installed."""
    recipients = {r for r in recipients if r and r != getattr(actor, "pk", None)}
    if recipients:
        events.emit(events.ALERT, code=code, title=title, recipient_ids=sorted(recipients), link=link,
                    entity_id=entity_id, **extra)
