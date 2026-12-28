"""Delayed training review.

RG01 — when a session closes, every passed (or attended) enrollment gets a review due P01 days later (90).
RG02 — the review opens on its due date (daily task `open_due`); before, nobody answers.
RG03 — the employee answers first (scores 1 to 5), then the manager; each answers once.
"""
from __future__ import annotations

import datetime as dt

from django.utils import timezone

from omni.core.settings import get_setting
from omni.sector import RuleError, emit, transition

from .models import Review

R = Review.State


def _delay(entity_id) -> int:
    try:
        return int(get_setting("training_reviews", "delay_days", entity=entity_id) or 90)
    except Exception:  # noqa: BLE001
        return 90


def on_session_closed(event, payload):
    from modules.training.models import Enrollment, Session
    session = Session.objects.filter(pk=payload.get("session_id")).first()
    if session is None:
        return
    base = session.ends_on or timezone.localdate()
    due = base + dt.timedelta(days=_delay(session.entity_id))
    for en in Enrollment.objects.filter(session=session, status=Enrollment.Status.PASSED):
        Review.objects.get_or_create(enrollment=en, defaults={"entity_id": session.entity_id, "due_on": due})


def open_due(today=None) -> int:
    today = today or timezone.localdate()
    n = 0
    for r in Review.objects.filter(state=R.WAITING, due_on__lte=today):
        r.state = R.DUE
        r.save()
        emit("training_reviews.due", r, employee_id=str(r.enrollment.employee_id))
        n += 1
    return n


def _score(v, field):
    try:
        v = int(v)
    except (TypeError, ValueError):
        raise RuleError("RG03", "Give a score from 1 to 5.", field) from None
    if not 1 <= v <= 5:
        raise RuleError("RG03", "Give a score from 1 to 5.", field)
    return v


def answer(r: Review, *, actor=None, applied=None, useful=None, comment: str = "", **_):
    if r.state == R.WAITING:
        raise RuleError("RG02", "The review opens on its due date.")
    r.applied, r.useful = _score(applied, "applied"), _score(useful, "useful")
    transition(r, R.EMPLOYEE, allowed=(R.DUE,), action="answer")
    r.comment = comment
    r.save()
    return r


def manager(r: Review, *, actor=None, score=None, comment: str = "", **_):
    r.manager_score = _score(score, "score")
    transition(r, R.DONE, allowed=(R.EMPLOYEE,), action="manager")
    r.manager_comment = comment
    r.save()
    return r
