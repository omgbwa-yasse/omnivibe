"""F16 — attachments of incidents, hazards and inspections (T12: type and size checked, private storage)."""
from __future__ import annotations

import os

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied

from .. import models as m
from .. import permissions as perms
from .common import actor_or_none, can, require
from .incidents import can_see

MAX_BYTES = 20 * 1024 * 1024
EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".heic", ".webp", ".docx", ".xlsx", ".csv", ".txt", ".mp4"}


def _target(x: m.Attachment):
    return x.incident or x.hazard or x.inspection


def _may_attach(actor, target) -> None:
    """RG21 — HSE managers attach to any open record; the reporter to his incident while it is only reported."""
    if isinstance(target, m.Incident):
        if not target.is_open:
            raise InvalidTransition(target.status, "attach")
        if can(actor, perms.MANAGE, target.entity_id):
            return
        if target.status == m.Incident.Status.REPORTED and target.reported_by_id == getattr(actor, "pk", None):
            return
        raise PermissionDenied(perms.MANAGE)
    require(actor, perms.MANAGE, target.entity_id)


@transaction.atomic
def add(*, actor, target, upload, title: str = "", medical: bool = False) -> m.Attachment:
    _may_attach(actor, target)
    if medical and not can(actor, perms.VIEW_MEDICAL, target.entity_id):
        raise PermissionDenied(perms.VIEW_MEDICAL)            # RG20: one cannot file what one cannot read
    if upload is None:
        raise ValidationError({"file": [_("Choose a file.")]})
    ext = os.path.splitext(upload.name)[1].lower()
    if ext not in EXTENSIONS:
        raise ValidationError({"file": [_("File type not allowed: %(e)s") % {"e": ext or "?"}]})
    if upload.size > MAX_BYTES:
        raise ValidationError({"file": [_("The file exceeds 20 MB.")]})
    key = {m.Incident: "incident", m.Hazard: "hazard", m.Inspection: "inspection"}[type(target)]
    x = m.Attachment.objects.create(entity_id=target.entity_id, **{key: target}, title=(title or upload.name)[:200],
                                    file=upload, size=upload.size, medical=medical,
                                    content_type=getattr(upload, "content_type", "") or "",
                                    uploaded_by=actor_or_none(actor), created_by=actor_or_none(actor))
    audit.log(actor=actor, action="ohs.attachment_added", obj=target, data={"title": x.title, "medical": medical})
    return x


def can_read(user, x: m.Attachment) -> bool:
    if x.medical and not can(user, perms.VIEW_MEDICAL, x.entity_id):
        return False
    if x.incident_id:
        return can_see(user, x.incident)
    return can(user, perms.VIEW, x.entity_id)


def visible(user, qs) -> list[m.Attachment]:
    return [x for x in qs if can_read(user, x)]


@transaction.atomic
def remove(*, actor, attachment: m.Attachment) -> None:
    """Evidence of a closed incident stays; otherwise the HSE manager (or the uploader of a reported incident)."""
    x = m.Attachment.objects.select_for_update().get(pk=attachment.pk)
    target = _target(x)
    if isinstance(target, m.Incident) and not target.is_open:
        raise InvalidTransition(target.status, "remove_attachment")
    if not (can(actor, perms.MANAGE, x.entity_id) or (
            isinstance(target, m.Incident) and target.status == "reported"
            and x.uploaded_by_id == getattr(actor, "pk", None))):
        raise PermissionDenied(perms.MANAGE)
    audit.log(actor=actor, action="ohs.attachment_removed", obj=target, data={"title": x.title})
    x.file.delete(save=False)
    x.delete()
