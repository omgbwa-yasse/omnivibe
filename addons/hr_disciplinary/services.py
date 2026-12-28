"""Rules of the disciplinary procedure (generic labour-code defaults, adjustable per entity).

RG01 — facts known for more than `prescription_days` (default 60) can no longer be pursued.
RG02 — the hearing takes place at least `notice_days` (default 2) after the convocation.
RG03 — a sanction is decided only after the hearing, and at most `decision_days` (default 30) after it.
RG04 — a suspension lasts 1 to `max_suspension_days` (default 8) days; other sanctions have no days.
RG05 — a decided case is closed, never edited; a dropped case keeps its facts.
"""
from __future__ import annotations

import datetime as dt

from django.utils import timezone

from omni.core.settings import get_setting
from omni.sector import RuleError, assign_number, emit, transition

from .models import Case

DEFAULTS = {"prescription_days": 60, "notice_days": 2, "decision_days": 30, "max_suspension_days": 8}


def setting(entity_id: int, key: str) -> int:
    try:
        v = get_setting("hr_disciplinary", key, entity=entity_id)
    except Exception:  # noqa: BLE001 - setting not declared or not readable: default
        v = None
    return int(v if v not in (None, "") else DEFAULTS[key])


def check_prescription(case: Case, today: dt.date | None = None) -> None:
    today = today or timezone.localdate()
    limit = setting(case.entity_id, "prescription_days")
    if (today - case.known_on).days > limit:
        raise RuleError("RG01", f"Facts known for more than {limit} days are prescribed.", "known_on")
    if case.fact_date > case.known_on:
        raise RuleError("RG01", "The facts cannot be known before they happened.", "known_on")


def convene(case: Case, *, actor=None, hearing_at: str, **_):
    """Send the convocation (today) for a hearing at `hearing_at` (ISO date-time)."""
    check_prescription(case)
    at = dt.datetime.fromisoformat(str(hearing_at))
    if timezone.is_naive(at):
        at = timezone.make_aware(at)
    today = timezone.localdate()
    notice = setting(case.entity_id, "notice_days")
    if (timezone.localtime(at).date() - today).days < notice:
        raise RuleError("RG02", f"The hearing must take place at least {notice} days after the convocation.",
                        "hearing_at")
    transition(case, Case.State.CONVENED, allowed=(Case.State.OPEN, Case.State.CONVENED), action="convene")
    case.hearing_at, case.convened_on = at, today
    if not case.number:
        assign_number(case, name="hr_disciplinary.case", pattern="DISC-{YYYY}-{SEQ:4}")
    case.save()
    emit("hr_disciplinary.convened", case, employee_id=case.employee_id)
    return case


def decide(case: Case, *, actor=None, sanction: str, reasons: str = "", suspension_days: int = 0,
           statement: str = "", **_):
    if case.state != Case.State.CONVENED or not case.hearing_at:
        raise RuleError("RG03", "Convene the employee to a hearing before deciding.")
    now = timezone.now()
    if now < case.hearing_at:
        raise RuleError("RG03", "The decision comes after the hearing.")
    limit = setting(case.entity_id, "decision_days")
    if (timezone.localdate() - timezone.localtime(case.hearing_at).date()).days > limit:
        raise RuleError("RG03", f"The decision must be taken within {limit} days of the hearing.")
    if sanction not in Case.Sanction.values:
        raise RuleError("RG04", "Unknown sanction.", "sanction")
    days = int(suspension_days or 0)
    if sanction == Case.Sanction.SUSPENSION:
        cap = setting(case.entity_id, "max_suspension_days")
        if not 1 <= days <= cap:
            raise RuleError("RG04", f"A suspension lasts from 1 to {cap} days.", "suspension_days")
    elif days:
        raise RuleError("RG04", "Only a suspension has a number of days.", "suspension_days")
    if sanction != Case.Sanction.NONE and not reasons.strip():
        raise RuleError("RG04", "Give the reasons of the sanction.", "reasons")
    transition(case, Case.State.DECIDED, allowed=(Case.State.CONVENED,), action="decide")
    case.sanction, case.suspension_days, case.reasons = sanction, days, reasons.strip()
    case.decided_on = timezone.localdate()
    if statement:
        case.employee_statement = statement
    case.save()
    emit("hr_disciplinary.decided", case, employee_id=case.employee_id, sanction=sanction)
    return case


def close(case: Case, *, actor=None, **_):
    transition(case, Case.State.CLOSED, allowed=(Case.State.DECIDED,), action="close")
    case.save()
    return case


def drop(case: Case, *, actor=None, reason: str = "", **_):
    if not reason.strip():
        raise RuleError("RG05", "Say why the procedure is dropped.", "reason")
    transition(case, Case.State.CANCELLED, allowed=(Case.State.OPEN, Case.State.CONVENED), action="drop")
    case.reasons = reason.strip()
    case.save()
    return case


def history(employee_id: int) -> list[dict]:
    """Sanctions of an employee, latest first (for the HR record)."""
    return [{"number": c.number, "sanction": c.sanction, "decided_on": c.decided_on.isoformat(),
             "days": c.suspension_days}
            for c in Case.objects.filter(employee_id=employee_id, state__in=(Case.State.DECIDED, Case.State.CLOSED))
            .order_by("-decided_on")]
