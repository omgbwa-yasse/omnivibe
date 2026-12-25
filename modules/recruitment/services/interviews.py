"""F11 — interviews: planning, jury, conflicts, iCalendar invitation, report."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.errors import InvalidTransition

from ..models import Application, Interview, InterviewPanelist, MessageTemplate
from . import messages
from .common import actor_or_none, notify, require_manage, touch

ST = Interview.Status


def conflicts(starts_at: dt.datetime, minutes: int, users: list[int], exclude=None) -> list[int]:
    end = starts_at + dt.timedelta(minutes=minutes)
    busy = set()
    for iv in Interview.objects.filter(status=ST.PLANNED, panelists__user_id__in=users,
                                       starts_at__lt=end, starts_at__gt=starts_at - dt.timedelta(hours=8)
                                       ).prefetch_related("panelists").distinct():
        if exclude is not None and iv.pk == exclude.pk:
            continue
        if iv.starts_at + dt.timedelta(minutes=iv.minutes) > starts_at:
            busy |= {p.user_id for p in iv.panelists.all() if p.user_id in users}
    return sorted(busy)


@transaction.atomic
def plan(*, actor, application: Application, starts_at: dt.datetime, minutes: int = 45, mode: str = "onsite",
         place: str = "", panel: list[int] | None = None, invite: MessageTemplate | None = None
         ) -> tuple[Interview, list[int]]:
    """Returns (interview, panel members already busy) — a conflict is a warning, not a refusal."""
    require_manage(actor, application.opening)
    if application.status != Application.Status.OPEN:
        raise InvalidTransition(application.status, "interview")
    if mode not in Interview.Mode.values:
        raise ValidationError({"mode": [_("Unknown value.")]})
    panel = panel or list(application.opening.panel.values_list("pk", flat=True))
    busy = conflicts(starts_at, minutes, panel)
    iv = Interview.objects.create(entity_id=application.entity_id, application=application, starts_at=starts_at,
                                  minutes=minutes, mode=mode, place=place, created_by=actor_or_none(actor))
    InterviewPanelist.objects.bulk_create([InterviewPanelist(interview=iv, user_id=u) for u in set(panel)])
    touch(application.candidate)
    notify("N04", entity_id=iv.entity_id, title=_("Interview with %(c)s on %(d)s") % {
        "c": application.candidate.full_name, "d": timezone.localtime(starts_at).strftime("%d/%m/%Y %H:%M")},
        recipients=set(panel), actor=actor, link=f"/recruitment/applications/{application.pk}")
    if invite is not None:
        messages.send(actor=actor, candidate=application.candidate, application=application, template=invite,
                      interview={"date": timezone.localtime(starts_at).strftime("%d/%m/%Y %H:%M"), "place": place})
    return iv, busy


@transaction.atomic
def interview_action(*, actor, interview: Interview, action: str, report: str = "") -> Interview:
    iv = Interview.objects.select_for_update().get(pk=interview.pk)
    require_manage(actor, iv.application.opening)
    target = {"done": ST.DONE, "cancel": ST.CANCELLED, "no_show": ST.NO_SHOW}.get(action)
    if target is None or iv.status != ST.PLANNED:
        if action == "report" and iv.status == ST.DONE:
            iv.report = report
            iv.save(update_fields=["report", "updated_at"])
            return iv
        raise InvalidTransition(iv.status, action)
    iv.status = target
    if report:
        iv.report = report
    iv.save(update_fields=["status", "report", "updated_at"])
    if target == ST.DONE:
        notify("N05", entity_id=iv.entity_id, title=_("Evaluation to submit: %(c)s") % {
            "c": iv.application.candidate.full_name},
            recipients=set(iv.panelists.values_list("user_id", flat=True)), actor=actor,
            link=f"/recruitment/applications/{iv.application_id}")
    return iv


def ics(iv: Interview) -> str:
    """S12 — iCalendar (RFC 5545) invitation for the jury."""
    fmt = "%Y%m%dT%H%M%SZ"
    start = iv.starts_at.astimezone(dt.UTC)
    end = start + dt.timedelta(minutes=iv.minutes)
    a = iv.application
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Omni//Recruitment//FR", "BEGIN:VEVENT",
             f"UID:{iv.pk}@omni", f"DTSTAMP:{timezone.now().astimezone(dt.UTC):{fmt}}", f"DTSTART:{start:{fmt}}",
             f"DTEND:{end:{fmt}}", f"SUMMARY:Entretien {a.candidate.full_name} — {a.opening.title}",
             f"LOCATION:{iv.place}", "END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(lines) + "\r\n"
