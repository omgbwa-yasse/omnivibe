"""SD01 — configuration by the module admin: categories, asset types (archived, never deleted) and SLA rules."""
from __future__ import annotations

from django.core.exceptions import ValidationError
from django.utils.text import slugify
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.models import Unit
from omni.core.permissions import ensure_perm

from .. import permissions as perms
from ..models import AssetType, Priority, SlaRule, TicketCategory

KINDS = {"categories": TicketCategory, "asset-types": AssetType}


def add_reference(*, actor, entity_id: int, kind: str, code: str, label: str, team_id=None, prefix: str = "",
                  is_workstation: bool = False):
    ensure_perm(actor, perms.ADMIN, entity_id=entity_id)
    model = KINDS[kind]
    code, label = slugify(code)[:40], label.strip()
    if not code or not label:
        raise ValidationError({"code": [_("Code and label are required.")]})
    if model.objects.filter(entity_id=entity_id, code=code).exists():
        raise ValidationError({"code": [_("This code already exists.")]})
    extra: dict = {}
    if model is TicketCategory and team_id:
        if not Unit.objects.filter(pk=team_id, entity_id=entity_id).exists():
            raise ValidationError({"team_id": [_("Choose a unit of this entity.")]})
        extra["team_id"] = int(team_id)
    if model is AssetType:
        if not prefix.strip():
            raise ValidationError({"prefix": [_("This field is required.")]})
        extra.update(prefix=prefix.strip().upper()[:10], is_workstation=is_workstation)
    obj = model.objects.create(entity_id=entity_id, code=code, labels={"fr": label, "en": label},
                               order=model.objects.filter(entity_id=entity_id).count() + 1, **extra)
    audit.log(actor=actor, action=f"helpdesk.{kind}_added", obj=obj, entity_id=entity_id)
    return obj


def toggle_reference(*, actor, kind: str, obj_id: int):
    obj = KINDS[kind].objects.get(pk=obj_id)
    ensure_perm(actor, perms.ADMIN, entity_id=obj.entity_id)
    obj.is_active = not obj.is_active
    obj.save(update_fields=["is_active"])
    return obj


def set_category_team(*, actor, category: TicketCategory, team_id) -> TicketCategory:
    ensure_perm(actor, perms.ADMIN, entity_id=category.entity_id)
    if team_id and not Unit.objects.filter(pk=team_id, entity_id=category.entity_id).exists():
        raise ValidationError({"team_id": [_("Choose a unit of this entity.")]})
    category.team_id = int(team_id) if team_id else None
    category.save(update_fields=["team"])
    return category


def save_sla(*, actor, entity_id: int, category_id, priority: str, response_hours: int,
             resolution_hours: int) -> SlaRule:
    """RG — response ≤ resolution; one rule per category × priority (no category = general rule)."""
    ensure_perm(actor, perms.ADMIN, entity_id=entity_id)
    if priority not in Priority.values:
        raise ValidationError({"priority": [_("Unknown priority.")]})
    if response_hours < 1 or resolution_hours < response_hours:
        raise ValidationError({"resolution_hours": [_("The resolution delay must be at least the response delay.")]})
    if category_id and not TicketCategory.objects.filter(pk=category_id, entity_id=entity_id).exists():
        raise ValidationError({"category_id": [_("Unknown category.")]})
    rule, _created = SlaRule.objects.update_or_create(
        entity_id=entity_id, category_id=category_id or None, priority=priority,
        defaults={"response_hours": response_hours, "resolution_hours": resolution_hours})
    audit.log(actor=actor, action="helpdesk.sla_saved", obj=rule, entity_id=entity_id,
              data={"response_hours": response_hours, "resolution_hours": resolution_hours})
    return rule


def delete_sla(*, actor, rule: SlaRule) -> None:
    ensure_perm(actor, perms.ADMIN, entity_id=rule.entity_id)
    audit.log(actor=actor, action="helpdesk.sla_deleted", obj=rule, entity_id=rule.entity_id)
    rule.delete()
