"""Module 53 Centre de formation.

RG01 registrations are accepted only for planned/open sessions; beyond capacity they go to the waiting
list; RG02 a confirmed registration is invoiced (payer or trainee) via 17 Ventes; a cancellation frees a
seat and promotes the first waiting registration; RG03 a session starts only with the minimum participants;
RG04 attendance is recorded for days inside the session; RG05 at closing, a certificate is issued when
attendance ≥ P01 % and, if the program has a passing score, score ≥ that score.
"""
from __future__ import annotations

import datetime as dt

from django.db import transaction
from django.utils import timezone

from modules.sales import services as sales
from omni.core.settings import get_setting
from omni.sector import D, RuleError, assign_number, emit, transition

from .models import AttendanceRecord, Certificate, Registration, TrainingSession

R = Registration.State
T = TrainingSession.State


def _confirmed(session) -> int:
    return session.registrations.filter(state__in=[R.CONFIRMED, R.COMPLETED]).count()


def _confirm(reg: Registration, actor=None) -> Registration:
    session = reg.session
    reg.state = R.CONFIRMED
    reg.invoice = sales.create_invoice(
        entity=reg.entity, customer=reg.payer or reg.trainee, origin=f"training:{reg.pk}", actor=actor,
        lines=[{"label": f"{session.program.title} du {session.start_date:%d/%m/%Y} — {reg.trainee.name}",
                "unit_price": session.price if session.price is not None else session.program.price}])
    reg.save()
    return reg


@transaction.atomic
def register(*, session: TrainingSession, trainee, payer=None, actor=None) -> Registration:
    session = TrainingSession.objects.select_for_update().get(pk=session.pk)
    if session.state not in (T.PLANNED, T.OPEN):
        raise RuleError("RG01", "La session n'accepte plus d'inscriptions.")
    if Registration.objects.filter(session=session, trainee=trainee).exclude(state=R.CANCELLED).exists():
        raise RuleError("RG01", "Stagiaire déjà inscrit.")
    reg, _ = Registration.objects.update_or_create(session=session, trainee=trainee, defaults={
        "entity": session.entity, "payer": payer, "state": R.WAITING, "created_by": actor})
    if _confirmed(session) < session.capacity:
        _confirm(reg, actor)
    emit("training_center.registered", reg, state=reg.state)
    return reg


@transaction.atomic
def cancel_registration(reg: Registration, *, actor=None) -> Registration:
    was_confirmed = reg.state == R.CONFIRMED
    transition(reg, R.CANCELLED, allowed={R.WAITING, R.CONFIRMED}, action="cancel")
    if reg.invoice and reg.invoice.state in ("posted", "partial", "paid"):
        sales.credit_note(reg.invoice, reason="Annulation d'inscription", actor=actor)
    reg.save()
    if was_confirmed:
        nxt = reg.session.registrations.filter(state=R.WAITING).order_by("created_at").first()
        if nxt:
            _confirm(nxt, actor)
    return reg


@transaction.atomic
def start(session: TrainingSession, *, actor=None) -> TrainingSession:
    if _confirmed(session) < session.min_participants:
        raise RuleError("RG03", f"Minimum de {session.min_participants} participants non atteint.")
    transition(session, T.RUNNING, allowed={T.PLANNED, T.OPEN}, action="start")
    session.save(update_fields=["state", "updated_at"])
    return session


@transaction.atomic
def record_attendance(session: TrainingSession, *, date: str | dt.date, present_ids: list, actor=None) -> int:
    day = dt.date.fromisoformat(date) if isinstance(date, str) else date
    if not (session.start_date <= day <= session.end_date):
        raise RuleError("RG04", "Date hors de la session.", "date")
    n = 0
    for reg in session.registrations.filter(state=R.CONFIRMED):
        AttendanceRecord.objects.update_or_create(registration=reg, date=day, defaults={
            "entity": session.entity, "present": reg.pk in [int(x) for x in present_ids]})
        n += 1
    return n


def attendance_percent(reg: Registration) -> int:
    days = (reg.session.end_date - reg.session.start_date).days + 1
    present = reg.attendance.filter(present=True).count()
    return int(present * 100 / days) if days else 0


@transaction.atomic
def close(session: TrainingSession, *, scores: dict | None = None, actor=None) -> dict:
    transition(session, T.CLOSED, allowed={T.RUNNING}, action="close")
    session.save(update_fields=["state", "updated_at"])
    threshold = int(get_setting("training_center", "certificate.min_attendance_percent", entity=session.entity))
    passing = session.program.passing_score
    issued = failed = 0
    for reg in session.registrations.filter(state=R.CONFIRMED):
        if scores and str(reg.pk) in scores:
            reg.score = D(scores[str(reg.pk)])
        pct = attendance_percent(reg)
        ok = pct >= threshold and (passing is None or (reg.score is not None and reg.score >= passing))
        reg.state = R.COMPLETED if ok else R.FAILED
        reg.save()
        if ok:
            cert = Certificate(entity=reg.entity, registration=reg, issued_on=timezone.localdate(),
                               attendance_percent=pct, hours=session.program.duration_hours)
            assign_number(cert, name="training.certificate",
                          pattern=get_setting("training_center", "numbering.certificate_pattern",
                                              entity=reg.entity))
            cert.save()
            emit("training_center.certificate_issued", cert)
            issued += 1
        else:
            failed += 1
    emit("training_center.session_closed", session)
    return {"certified": issued, "not_certified": failed}
