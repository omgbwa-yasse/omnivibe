"""F10 — safety inspections with checklists; each failed point may become a preventive action."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.errors import InvalidTransition

from .. import models as m
from .. import permissions as perms
from .common import actor_or_none, next_number, notify, require

ANSWERS = ("ok", "ko", "na")


@transaction.atomic
def plan(*, actor, entity_id: int, site: m.Site, template: m.InspectionTemplate, planned_on: dt.date,
         inspector_id: int | None = None, zone: m.Zone | None = None) -> m.Inspection:
    """A15."""
    require(actor, perms.MANAGE, entity_id)
    if site.entity_id != entity_id or template.entity_id != entity_id or not template.is_active:
        raise ValidationError({"template_id": _("Unknown value.")})
    if zone is not None and zone.site_id != site.pk:
        raise ValidationError({"zone_id": _("The zone is not on this site.")})
    x = m.Inspection(entity_id=entity_id, site=site, zone=zone, template=template, planned_on=planned_on,
                     inspector_id=inspector_id, created_by=actor_or_none(actor))
    x.number = next_number("inspection", entity_id, planned_on)
    x.save()
    audit.log(actor=actor, action="ohs.inspection_planned", obj=x)
    if inspector_id:
        notify("N07", entity_id=entity_id, title=_("Inspection %(n)s planned on %(d)s") % {
            "n": x.number, "d": planned_on.isoformat()}, recipients={inspector_id}, link="/ohs/inspections",
            actor=actor)
    return x


@transaction.atomic
def record(*, actor, inspection: m.Inspection, answers: dict, notes: str = "",
           done_on: dt.date | None = None) -> m.Inspection:
    """A16 — RG15: every point of the checklist is answered ok / ko / na."""
    x = m.Inspection.objects.select_for_update().get(pk=inspection.pk)
    require(actor, perms.MANAGE, x.entity_id)
    if x.status != m.Inspection.Status.PLANNED:
        raise InvalidTransition(x.status, m.Inspection.Status.DONE)
    codes = [it["code"] for it in x.template.items]
    if not isinstance(answers, dict) or set(answers) != set(codes) or any(
            answers[c] not in ANSWERS for c in codes):
        raise ValidationError({"answers": _("Answer every point with ok, ko or n/a.")})
    done_on = done_on or timezone.localdate()
    if done_on > timezone.localdate():
        raise ValidationError({"done_on": _("The date is in the future.")})
    x.answers, x.notes, x.done_on, x.status = {c: answers[c] for c in codes}, notes, done_on, "done"
    if not x.inspector_id:
        x.inspector = actor_or_none(actor)
    x.save()
    audit.log(actor=actor, action="ohs.inspection_done", obj=x, data={"score": x.score})
    return x


@transaction.atomic
def cancel(*, actor, inspection: m.Inspection) -> m.Inspection:
    x = m.Inspection.objects.select_for_update().get(pk=inspection.pk)
    require(actor, perms.MANAGE, x.entity_id)
    if x.status != m.Inspection.Status.PLANNED:
        raise InvalidTransition(x.status, m.Inspection.Status.CANCELLED)
    x.status = m.Inspection.Status.CANCELLED
    x.save(update_fields=["status", "updated_at"])
    return x


def failed_points(x: m.Inspection) -> list[dict]:
    return [it for it in x.template.items if x.answers.get(it["code"]) == "ko"]
