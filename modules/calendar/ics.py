"""F11 — iCalendar export (RFC 5545), written without dependency.

Times are written in UTC (`Z`), which every client converts to its own zone; the entity's zone
(P11) is announced with X-WR-TIMEZONE. Private events seen by a third party become "Busy".
"""
from __future__ import annotations

import datetime as dt
from collections.abc import Iterable

from django.utils import timezone
from django.utils.translation import gettext as _

from .models import Event


def _escape(text: str) -> str:
    return (text or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r\n", "\\n") \
        .replace("\n", "\\n")


def _fold(line: str) -> str:
    """Lines longer than 75 octets are folded (RFC 5545 §3.1)."""
    raw = line.encode("utf-8")
    if len(raw) <= 75:
        return line
    parts: list[str] = []
    chunk = b""
    for ch in line:
        b = ch.encode("utf-8")
        if len(chunk) + len(b) > (75 if not parts else 74):
            parts.append(chunk.decode("utf-8"))
            chunk = b""
        chunk += b
    parts.append(chunk.decode("utf-8"))
    return "\r\n ".join(parts)


def _utc(value: dt.datetime) -> str:
    return value.astimezone(dt.UTC).strftime("%Y%m%dT%H%M%SZ")


def render(events: Iterable[Event], *, can_see, tz_name: str, name: str = "Omni") -> bytes:
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Omni//Calendar 10//FR", "CALSCALE:GREGORIAN",
             "METHOD:PUBLISH", f"X-WR-CALNAME:{_escape(name)}", f"X-WR-TIMEZONE:{tz_name}"]
    stamp = _utc(timezone.now())
    for ev in events:
        detail = can_see(ev)
        lines += ["BEGIN:VEVENT", f"UID:{ev.pk}@omni", f"DTSTAMP:{stamp}", f"DTSTART:{_utc(ev.start)}",
                  f"DTEND:{_utc(ev.end)}", f"LAST-MODIFIED:{_utc(ev.updated_at)}",
                  f"SUMMARY:{_escape(ev.title if detail else _('Busy'))}",
                  f"STATUS:{ {'tentative': 'TENTATIVE', 'confirmed': 'CONFIRMED'}.get(ev.status, 'CANCELLED') }",
                  f"CLASS:{'PUBLIC' if ev.visibility == Event.Visibility.PUBLIC else 'PRIVATE'}"]
        if detail:
            if ev.location:
                lines.append(f"LOCATION:{_escape(ev.location)}")
            if ev.description:
                lines.append(f"DESCRIPTION:{_escape(ev.description)}")
            if ev.organizer.email:
                lines.append(f"ORGANIZER;CN={_escape(ev.organizer.get_full_name())}:mailto:{ev.organizer.email}")
            for p in ev.participants.all():
                who = p.user.get_full_name() if p.user else p.external_name
                mail = p.user.email if p.user else p.external_email
                partstat = {"invited": "NEEDS-ACTION", "accepted": "ACCEPTED", "declined": "DECLINED",
                            "tentative": "TENTATIVE"}[p.response]
                lines.append(f"ATTENDEE;CN={_escape(who)};PARTSTAT={partstat}:mailto:{mail or 'noreply@omni.invalid'}")
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return ("\r\n".join(_fold(line) for line in lines) + "\r\n").encode("utf-8")
