"""F02–F04 — openings, pipelines copied from a template (RG03), publication and filling (RG10)."""
from __future__ import annotations

from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit, sequences
from omni.core.errors import InvalidTransition
from omni.core.models import Entity

from .. import events
from .. import permissions as perms
from ..models import Opening, OpeningStage, PipelineTemplate, Requisition, StageRole
from ..settings import as_bool, setting
from .common import actor_or_none, ensure_enabled, require, require_manage

S = Opening.Status
FIELDS = ("title", "job", "unit", "contract_kind", "location", "description", "profile", "salary_shown", "deadline",
          "headcount", "internal", "recruiter", "scorecard")


def pipeline_errors(stages) -> list[str]:
    """RG03 — exactly one `offer` and one `hired` stage; `hired` last."""
    rows = list(stages.stages.all()) if hasattr(stages, "stages") else list(stages)
    roles = [s.role if hasattr(s, "role") else s["role"] for s in rows]
    errors = []
    if roles.count(StageRole.OFFER) != 1:
        errors.append(_("One offer stage exactly."))
    if roles.count(StageRole.HIRED) != 1 or roles[-1:] != [StageRole.HIRED]:
        errors.append(_("One hired stage exactly, in last place."))
    if len(rows) < 3:
        errors.append(_("At least three stages."))
    return errors


@transaction.atomic
def save_pipeline(*, actor, entity_id: int, code: str, name: str, stages: list[dict],
                  template: PipelineTemplate | None = None) -> PipelineTemplate:
    require(actor, perms.MANAGE_REFERENCE, entity_id)
    if errs := pipeline_errors(stages):
        raise ValidationError({"stages": errs})
    t = template or PipelineTemplate(entity_id=entity_id, code=code)
    t.name = name or t.name
    t.save()
    t.stages.all().delete()
    for i, st in enumerate(stages):
        t.stages.create(name=st["name"], role=st["role"], order=i)
    return t


@transaction.atomic
def create_opening(*, actor, entity_id: int, data: dict[str, Any], template: PipelineTemplate,
                   requisition: Requisition | None = None, panel: list[int] | None = None) -> Opening:
    """F02 — from an approved requisition (or directly when P03 allows); pipeline copied (RG03)."""
    require(actor, perms.MANAGE, entity_id)
    if requisition is None and not as_bool("opening.without_requisition", entity_id):
        raise ValidationError({"requisition": [_("An approved requisition is required (P03).")]})
    if requisition is not None:
        if requisition.entity_id != entity_id or requisition.status != Requisition.Status.APPROVED:
            raise ValidationError({"requisition": [_("Choose an approved requisition.")]})
        data = {"title": requisition.job.name, "job": requisition.job, "unit": requisition.unit,
                "contract_kind": requisition.contract_kind, "headcount": requisition.headcount, **data}
    if template.entity_id != entity_id or (errs := pipeline_errors(template)):
        raise ValidationError({"template": errs if template.entity_id == entity_id else [_("Unknown value.")]})
    o = Opening(entity_id=entity_id, requisition=requisition, created_by=actor_or_none(actor),
                updated_by=actor_or_none(actor))
    _apply(o, data)
    o.number = sequences.next_number(name="recruitment_opening", pattern=setting("numbering.opening_pattern",
                                                                                 entity_id),
                                     entity=Entity.objects.get(pk=entity_id), on=timezone.localdate())
    if o.recruiter_id is None:
        o.recruiter = actor_or_none(actor)
    o.save()
    for st in template.stages.all():
        OpeningStage.objects.create(opening=o, name=st.name, role=st.role, order=st.order)
    if panel:
        o.panel.set(panel)
    audit.log(actor=actor, action="recruitment.opening_created", obj=o, data={"number": o.number})
    return o


def _apply(o: Opening, data: dict[str, Any]) -> None:
    for k, v in data.items():
        if k.removesuffix("_id") not in FIELDS:
            raise ValidationError({k: [_("This field cannot be set here.")]})
        setattr(o, k, v)
    errors = {}
    if not (o.title or "").strip():
        errors["title"] = [_("This field is required.")]
    for f in ("job", "unit", "scorecard"):
        if getattr(o, f"{f}_id", None) and getattr(o, f).entity_id != o.entity_id:
            errors[f] = [_("Choose a value of this entity.")]
    if not o.job_id or not o.unit_id:
        errors.setdefault("job", [_("Job and unit are required.")])
    if not o.headcount or o.headcount < 1:
        errors["headcount"] = [_("At least one position.")]
    if errors:
        raise ValidationError(errors)


@transaction.atomic
def update_opening(*, actor, opening: Opening, data: dict[str, Any], panel: list[int] | None = None) -> Opening:
    require_manage(actor, opening)
    if opening.status in (S.FILLED, S.CANCELLED):
        raise InvalidTransition(opening.status, "update")
    _apply(opening, data)
    opening.updated_by = actor_or_none(actor)
    opening.save()
    if panel is not None:
        opening.panel.set(panel)
    return opening


@transaction.atomic
def opening_action(*, actor, opening: Opening, action: str) -> Opening:
    o = Opening.objects.select_for_update().get(pk=opening.pk)
    require_manage(actor, o)
    allowed = {"publish": (S.DRAFT, S.PAUSED), "pause": (S.PUBLISHED,), "fill": (S.PUBLISHED, S.PAUSED),
               "cancel": (S.DRAFT, S.PUBLISHED, S.PAUSED)}
    if o.status not in allowed.get(action, ()):
        raise InvalidTransition(o.status, action)
    o.status = {"publish": S.PUBLISHED, "pause": S.PAUSED, "fill": S.FILLED, "cancel": S.CANCELLED}[action]
    if action == "publish" and not o.published_at:
        o.published_at = timezone.now()
    if action == "fill":
        o.filled_at = timezone.now()
    o.updated_by = actor_or_none(actor)
    o.save()
    audit.log(actor=actor, action=f"recruitment.opening_{action}", obj=o)
    if action == "publish":
        events.emit(events.OPENING_PUBLISHED, entity_id=o.entity_id, opening_id=str(o.pk), internal=o.internal)
        if o.internal and as_bool("internal.notify_employees", o.entity_id):
            from modules.hr import interface as hr

            from .common import notify
            users = set(hr.working_employees(o.entity_id).exclude(user=None).values_list("user_id", flat=True))
            notify("N02", entity_id=o.entity_id, title=_("Internal opening: %(t)s") % {"t": o.title},
                   recipients=users, actor=actor, link="/recruitment/internal")
    return o


def ensure_open(opening: Opening) -> None:
    ensure_enabled("recruitment", opening.entity_id)
    if opening.status not in Opening.OPEN:
        raise InvalidTransition(opening.status, "apply")


def first_stage(opening: Opening) -> OpeningStage:
    return opening.stages.order_by("order").first()
