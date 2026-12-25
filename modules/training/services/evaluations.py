"""F17–F18 — hot evaluation by the participant, cold evaluation by the manager (RG15)."""
from __future__ import annotations

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.permissions import PermissionDenied

from .. import permissions as perms
from ..models import Evaluation, EvaluationForm, EvaluationQuestion, SkillAssessment
from .common import can_on, is_officer, is_self


def may_answer(actor, ev: Evaluation) -> bool:
    e = ev.enrollment.employee
    if ev.kind == EvaluationForm.Kind.REACTION:
        return is_self(actor, e)
    return not is_self(actor, e) and (is_officer(actor, e.entity_id) or can_on(actor, perms.ASSESS, e))


@transaction.atomic
def submit(*, actor, evaluation: Evaluation, answers: dict, validate_skills: bool = True) -> Evaluation:
    if not may_answer(actor, evaluation):
        raise PermissionDenied(perms.VIEW)
    if evaluation.submitted_at:
        raise ValidationError({"answers": _("This evaluation has already been answered.")})       # RG15
    if evaluation.enrollment.status not in ("passed", "failed"):
        raise ValidationError({"answers": _("Only a participant who attended can answer.")})
    clean, scores = {}, []
    for q in evaluation.form.questions.all():
        v = answers.get(q.code)
        if q.kind == EvaluationQuestion.Kind.SCORE:
            if v in (None, ""):
                raise ValidationError({q.code: _("Answer this question.")})
            v = int(v)
            if not 1 <= v <= 5:
                raise ValidationError({q.code: _("Score between 1 and 5.")})
            scores.append(v)
        else:
            v = str(v or "")[:2000]
        clean[q.code] = v
    evaluation.answers = clean
    evaluation.average = (Decimal(sum(scores)) / len(scores)).quantize(Decimal("0.01")) if scores else None
    evaluation.submitted_by, evaluation.submitted_at = actor, timezone.now()
    evaluation.save(update_fields=["answers", "average", "submitted_by", "submitted_at", "updated_at"])
    if evaluation.kind == EvaluationForm.Kind.FOLLOW_UP and validate_skills:
        from .skills import decide
        for a in SkillAssessment.objects.filter(employee=evaluation.enrollment.employee,
                                                session=evaluation.enrollment.session,
                                                status=SkillAssessment.Status.PROPOSED):
            decide(actor=actor, assessment=a, approve=True)
    return evaluation


def pending_for(actor, entity_id: int):
    """Evaluations the actor has to answer."""
    from modules.hr import interface as hr
    e = hr.employee_for_user(actor.pk, entity_id)
    qs = Evaluation.objects.filter(entity_id=entity_id, submitted_at__isnull=True).select_related(
        "enrollment__employee", "enrollment__session__course", "form")
    mine = list(qs.filter(kind="reaction", enrollment__employee=e)) if e else []
    others = [ev for ev in qs.filter(kind="follow_up", due_on__lte=timezone.localdate()) if may_answer(actor, ev)]
    return mine + others
