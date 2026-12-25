from __future__ import annotations

import datetime as dt
from decimal import Decimal, InvalidOperation

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from modules.projects import permissions as P
from modules.projects.services.project import create_project
from omni.core.permissions import has_perm
from omni.core.settings import get_setting

from .models import Request

NAME = "projects_intake"
SCORES = ("value", "urgency", "alignment", "risk")


def _date(v):
    return dt.date.fromisoformat(v) if v else None


def submit(*, user, entity_id: int, **f) -> Request:
    if not has_perm(user, P.VIEW, entity_id=entity_id):
        raise PermissionDenied(P.VIEW)
    errors = {}
    title, need = str(f.get("title", "")).strip(), str(f.get("need", "")).strip()
    if not title:
        errors["title"] = ["Donnez un intitulé."]
    if not need:
        errors["need"] = ["Décrivez le besoin et les bénéfices attendus."]
    try:
        budget = Decimal(str(f.get("estimated_budget") or 0))
        assert budget >= 0
    except (InvalidOperation, AssertionError):
        errors["estimated_budget"] = ["Montant invalide."]
        budget = Decimal(0)
    start, end = _date(f.get("wished_start")), _date(f.get("wished_end"))
    if start and end and end < start:
        errors["wished_end"] = ["La fin doit suivre le début."]
    if errors:
        raise ValidationError(errors)
    return Request.objects.create(
        entity_id=entity_id,
        title=title[:200],
        need=need,
        requester=user,
        estimated_budget=budget,
        wished_start=start,
        wished_end=end,
    )


def score(*, user, request: Request, **f) -> Request:
    if not has_perm(user, P.ADD, entity_id=request.entity_id):
        raise PermissionDenied(P.ADD)
    errors = {}
    for k in SCORES:
        if k in f:
            try:
                v = int(f[k])
                assert 1 <= v <= 5
                setattr(request, k, v)
            except (TypeError, ValueError, AssertionError):
                errors[k] = ["Note de 1 à 5."]
    if errors:
        raise ValidationError(errors)
    request.save()
    return request


@transaction.atomic
def decide(*, user, request: Request, approve: bool, note: str = "") -> Request:
    if not has_perm(user, P.ADD, entity_id=request.entity_id):
        raise PermissionDenied(P.ADD)
    if request.status != Request.Status.SUBMITTED:
        raise ValidationError({"__all__": ["Cette demande a déjà été tranchée."]})
    if approve:
        need = int(get_setting(NAME, "min_score", entity=request.entity_id) or 0)
        if request.score is None:
            raise ValidationError({"__all__": ["Notez la demande (4 critères) avant de l'approuver."]})
        if request.score < need:
            raise ValidationError({"__all__": [f"Score {request.score}/20 inférieur au minimum de {need}."]})
        start = request.wished_start or timezone.localdate()
        end = request.wished_end or start + dt.timedelta(days=90)
        request.project = create_project(
            actor=user,
            entity_id=request.entity_id,
            name=request.title[:200],
            start_date=start,
            end_date=end,
            description=request.need[:5000],
            budget_amount=request.estimated_budget,
        )
    elif not note.strip():
        raise ValidationError({"decision_note": ["Expliquez le refus au demandeur."]})
    request.status = Request.Status.APPROVED if approve else Request.Status.REJECTED
    request.decision_note, request.decided_by, request.decided_at = note.strip(), user, timezone.now()
    request.save()
    return request
