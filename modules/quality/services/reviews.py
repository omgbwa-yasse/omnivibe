"""Management review (F09 — §9.3): inputs computed, frozen when held (RG10); decisions become actions."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext as _

from omni.core.activation import ensure_enabled
from omni.core.errors import InvalidTransition
from omni.core.permissions import ensure_perm

from .. import events
from .. import permissions as perms
from ..models import Action, ManagementReview, ReviewDecision
from ..selectors import report_actions, report_complaints, report_ncs, report_objectives
from ._common import log, required, save

R = ManagementReview.Status


def compute_inputs(entity_id: int, start: dt.date, end: dt.date) -> dict:
    """§9.3.2 b)–f): non-conformities and corrective actions, customer feedback, objectives, effectiveness."""
    return {"nonconformities": report_ncs(entity_id, start, end), "actions": report_actions(entity_id, start, end),
            "complaints": report_complaints(entity_id, start, end), "objectives": report_objectives(entity_id),
            "period": [start.isoformat(), end.isoformat()]}


@transaction.atomic
def create_review(*, actor, entity_id: int, title: str, held_on: dt.date, period_start: dt.date,
                  period_end: dt.date, participants: str = "") -> ManagementReview:
    """A11."""
    ensure_enabled("quality", entity_id)
    ensure_perm(actor, perms.REVIEW, entity_id=entity_id)
    if period_end < period_start:
        raise ValidationError({"period_end": [_("The period ends before it starts.")]})
    r = ManagementReview.objects.create(entity_id=entity_id, title=required(title, "title", _("Give a title.")),
                                        held_on=held_on, period_start=period_start, period_end=period_end,
                                        participants=participants, created_by=actor, updated_by=actor)
    log(r, actor, "quality.review_created")
    return r


def inputs_of(r: ManagementReview) -> dict:
    """Frozen inputs once held; live figures while in draft."""
    return r.inputs if r.status == R.HELD else compute_inputs(r.entity_id, r.period_start, r.period_end)


@transaction.atomic
def hold_review(*, actor, review: ManagementReview, conclusions: str, participants: str | None = None
                ) -> ManagementReview:
    """A12 — RG10."""
    r = ManagementReview.objects.select_for_update().get(pk=review.pk)
    ensure_perm(actor, perms.REVIEW, entity_id=r.entity_id)
    if r.status != R.DRAFT:
        raise InvalidTransition(r.status, R.HELD)
    r.conclusions = required(conclusions, "conclusions", _("Write the conclusions."))
    if participants is not None:
        r.participants = participants
    r.inputs, r.status = compute_inputs(r.entity_id, r.period_start, r.period_end), R.HELD
    save(r, actor, ["conclusions", "participants", "inputs", "status"])
    log(r, actor, events.REVIEW_HELD)
    events.emit(events.REVIEW_HELD, id=str(r.id), entity_id=r.entity_id, actor_id=actor.pk,
                link=f"/quality/reviews/{r.id}")
    return r


@transaction.atomic
def add_decision(*, actor, review: ManagementReview, text: str, owner_id: int | None = None,
                 due_on: dt.date | None = None) -> ReviewDecision:
    """§9.3.3 — a decision; with an owner it becomes an improvement action."""
    ensure_perm(actor, perms.REVIEW, entity_id=review.entity_id)
    text = required(text, "text", _("Write the decision."))
    action = None
    if owner_id:
        from .actions import create_action
        action = create_action(actor=actor, entity_id=review.entity_id, title=text[:200], owner_id=owner_id,
                               kind=Action.Kind.IMPROVEMENT, due_on=due_on,
                               description=_("Decision of the management review %(t)s") % {"t": review.title},
                               system=True)
    d = ReviewDecision.objects.create(entity_id=review.entity_id, review=review, text=text, action=action,
                                      created_by=actor, updated_by=actor)
    log(review, actor, "quality.review_decision", action_number=action.number if action else None)
    return d
