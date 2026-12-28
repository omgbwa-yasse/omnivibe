"""Video meetings.

RG01 — Jitsi: the link is generated (server P01, meet.jit.si by default) with a random, unguessable room name;
       Meet, Teams, Zoom: the link is typed and must belong to the service's domain (meet.google.com,
       teams.microsoft.com / teams.live.com, *.zoom.us); "other": any https link.
RG02 — the link is added once at the end of the event description ("Visioconférence : <link>"), so invitations
       and calendar exports (.ics) carry it; changing the link replaces that line.
RG03 — P02 (false by default): every new event of the entity gets a Jitsi link automatically.
"""
from __future__ import annotations

import re
import secrets

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from omni.core.activation import is_enabled
from omni.core.settings import get_setting
from omni.sector import RuleError, emit

from .models import Meeting

DOMAINS = {"meet": (r"meet\.google\.com",), "teams": (r"teams\.microsoft\.com", r"teams\.live\.com"),
           "zoom": (r"([a-z0-9-]+\.)?zoom\.us",)}
LINE = "Visioconférence : "


def _setting(entity_id, key, default):
    try:
        v = get_setting("calendar_video", key, entity=entity_id)
        return default if v in (None, "") else v
    except Exception:  # noqa: BLE001
        return default


def _room(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (title or "reunion").lower()).strip("-")[:30] or "reunion"
    return f"{slug}-{secrets.token_hex(6)}"


@receiver(pre_save, sender=Meeting)
def _check(sender, instance: Meeting, **_):
    m = instance
    m.entity_id = m.event.entity_id
    if m.provider == Meeting.Provider.JITSI:
        if not m.url:
            server = str(_setting(m.entity_id, "jitsi_server", "meet.jit.si")).rstrip("/")
            server = re.sub(r"^https?://", "", server)
            m.url = f"https://{server}/{_room(m.event.title)}"
        return
    if not m.url.lower().startswith("https://"):
        raise RuleError("RG01", "Give the https link of the meeting.", "url")
    host = re.sub(r"^https://", "", m.url, flags=re.I).split("/")[0].lower()
    if m.provider in DOMAINS and not any(re.fullmatch(d, host) for d in DOMAINS[m.provider]):
        raise RuleError("RG01", "This link does not belong to the chosen service.", "url")


@receiver(post_save, sender=Meeting)
def _describe(sender, instance: Meeting, **_):
    ev = instance.event
    lines = [ln for ln in (ev.description or "").splitlines() if not ln.startswith(LINE)]
    lines.append(LINE + instance.url + (f" (code {instance.passcode})" if instance.passcode else ""))
    text = "\n".join(lines).strip()[:5000]
    type(ev).objects.filter(pk=ev.pk).update(description=text)
    emit("calendar_video.linked", instance, url=instance.url, event_id=str(ev.pk))


def on_event_created(event: str, payload: dict) -> None:
    from modules.calendar.models import Event
    entity_id = payload.get("entity_id")
    if not entity_id or not is_enabled("calendar_video", entity_id) or not _setting(entity_id, "auto_jitsi", False):
        return
    import uuid
    try:
        eid = uuid.UUID(str(payload.get("event_id")))
    except (TypeError, ValueError):
        return  # not a calendar event of this module
    ev = Event.objects.filter(pk=eid).first()
    if ev is not None and not Meeting.objects.filter(event=ev).exists():
        Meeting.objects.create(entity_id=ev.entity_id, event=ev)
