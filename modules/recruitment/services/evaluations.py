"""F12, F13 — scorecards and jury evaluations: weighted overall (RG09), frozen once submitted, blind (D2)."""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied

from .. import permissions as perms
from ..models import Application, Evaluation, EvaluationScore, Interview, Scorecard, ScorecardCriterion
from ..settings import as_bool
from .common import can, can_manage_opening, on_panel, require, touch

FORBIDDEN = ("âge", "age ", "sexe", "femme", "homme", "religion", "ethnie", "enceinte", "grossesse", "mariage",
             "marié", "célibataire", "enfant", "nationalité", "origine", "handicap", "syndicat")


def criterion_warnings(label: str) -> list[str]:
    """N3 — non-discrimination: a criterion using a protected ground is flagged."""
    low = f" {label.lower()} "
    return [w.strip() for w in FORBIDDEN if w in low]


@transaction.atomic
def save_scorecard(*, actor, entity_id: int, code: str, name: str, criteria: list[dict],
                   scorecard: Scorecard | None = None) -> tuple[Scorecard, list[str]]:
    require(actor, perms.MANAGE_REFERENCE, entity_id)
    if not criteria:
        raise ValidationError({"criteria": [_("At least one criterion.")]})
    card = scorecard or Scorecard(entity_id=entity_id, code=code)
    if scorecard and EvaluationScore.objects.filter(criterion__scorecard=scorecard).exists():
        raise ValidationError({"criteria": [_("This scorecard is used: copy it instead.")]})
    card.name = name or card.name
    card.save()
    card.criteria.all().delete()
    warnings = []
    for i, c in enumerate(criteria):
        w = int(c.get("weight") or 1)
        if not 1 <= w <= 5:
            raise ValidationError({"criteria": [_("Weight between 1 and 5.")]})
        ScorecardCriterion.objects.create(scorecard=card, label=c["label"], description=c.get("description", ""),
                                          weight=w, order=i)
        warnings += criterion_warnings(c["label"])
    return card, sorted(set(warnings))


def may_evaluate(actor, application: Application) -> bool:
    o = application.opening
    return bool(can_manage_opening(actor, o) or on_panel(actor, o)
                or can(actor, perms.EVALUATE, o.entity_id, o.unit_id))


def overall(scores: list[tuple[int, int]]) -> Decimal | None:
    """RG09 — Σ(score × weight) / Σ(weight), two decimals."""
    total = sum(w for _s, w in scores)
    if not total:
        return None
    return (Decimal(sum(s * w for s, w in scores)) / Decimal(total)).quantize(Decimal("0.01"), ROUND_HALF_UP)


@transaction.atomic
def evaluate(*, actor, application: Application, scores: dict[str, int], recommendation: str = "",
             comment: str = "", submit: bool = False, interview: Interview | None = None) -> Evaluation:
    if not may_evaluate(actor, application):
        raise PermissionDenied(perms.EVALUATE)
    card = application.opening.scorecard
    if card is None:
        raise ValidationError({"scorecard": [_("The opening has no scorecard.")]})
    ev, _c = Evaluation.objects.get_or_create(application=application, evaluator=actor,
                                              defaults={"entity_id": application.entity_id, "interview": interview,
                                                        "created_by": actor})
    if ev.submitted_at:
        raise InvalidTransition("submitted", "update")
    criteria = {str(c.pk): c for c in card.criteria.all()}
    for key, value in scores.items():
        if key not in criteria:
            raise ValidationError({"scores": [_("Unknown criterion.")]})
        v = int(value)
        if not 1 <= v <= 5:
            raise ValidationError({"scores": [_("Score between 1 and 5.")]})
        EvaluationScore.objects.update_or_create(evaluation=ev, criterion=criteria[key], defaults={"score": v})
    if recommendation and recommendation not in Evaluation.Recommendation.values:
        raise ValidationError({"recommendation": [_("Unknown value.")]})
    ev.recommendation, ev.comment = recommendation or ev.recommendation, comment or ev.comment
    rows = [(s.score, s.criterion.weight) for s in ev.scores.select_related("criterion")]
    ev.overall = overall(rows)
    if submit:
        if len(rows) < len(criteria) or not ev.recommendation:
            raise ValidationError({"scores": [_("Score every criterion and give a recommendation.")]})
        ev.submitted_at = timezone.now()
    ev.save()
    touch(application.candidate)
    return ev


def summary(*, actor, application: Application) -> dict:
    """D2 — a jury member sees the others only after submitting their own (P05); the recruiter sees all."""
    if not may_evaluate(actor, application):
        raise PermissionDenied(perms.EVALUATE)
    evals = list(application.evaluations.select_related("evaluator").prefetch_related("scores__criterion"))
    mine = next((e for e in evals if e.evaluator_id == actor.pk), None)
    sees_all = can_manage_opening(actor, application.opening) or not as_bool("evaluation.blind",
                                                                             application.entity_id) or bool(
        mine and mine.submitted_at)
    shown = [e for e in evals if e.submitted_at and (sees_all or e.evaluator_id == actor.pk)]
    hidden = sum(1 for e in evals if e.submitted_at and e not in shown)
    submitted = [e for e in evals if e.submitted_at]
    return {"mine": mine, "shown": shown, "hidden": hidden,
            "average": overall([(e.overall, 1) for e in submitted if e.overall is not None]) if sees_all else None}
