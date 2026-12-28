"""CRM activities ↔ calendar.

RG01 — a planned activity with a time and a salesperson becomes an event of that person's calendar, created by
       the calendar's own service (`create_event`, in the salesperson's name): title "<type> : <subject>", start =
       date + time, duration of the activity (P01 minutes, 30, when none), the lead or opportunity in the text.
RG02 — moving the activity moves the event (`update_event`); done keeps it; cancelling it cancels the event.
RG03 — moving or cancelling the event in the calendar updates the activity (date, time, duration; cancellation
       through the CRM workflow with the reason "annulé dans l'agenda"). A change coming back is ignored when it
       changes nothing, so there is no loop.
RG04 — a refusal of the calendar (rights, conflict) never blocks the CRM: the error is kept on the link.
"""
from __future__ import annotations

import datetime as dt

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from omni.core.activation import is_enabled
from omni.core.settings import get_setting

from .models import Link


def _default_minutes(entity_id) -> int:
    try:
        return int(get_setting("crm_calendar_sync", "default_minutes", entity=entity_id) or 30)
    except Exception:  # noqa: BLE001
        return 30


def _span(act):
    start = timezone.make_aware(dt.datetime.combine(act.due_on, act.due_time), timezone.get_current_timezone())
    return start, start + dt.timedelta(minutes=act.duration_minutes or _default_minutes(act.entity_id))


def _text(act) -> str:
    about = act.lead or act.opportunity
    return f"{about}\n{act.note}".strip()[:5000] if about else (act.note or "")[:5000]


def sync(act) -> Link | None:
    from modules.calendar.services.calendar import cancel_event, create_event, update_event
    link = Link.objects.filter(activity=act).select_related("event").first()
    try:
        if act.status == "cancelled":
            if link and link.event.status != "cancelled":
                cancel_event(actor=act.owner, event=link.event, reason="Activité annulée dans le CRM")
            return link
        if act.status != "planned" or not act.due_time or not act.owner_id:
            return link
        start, end = _span(act)
        title = f"{act.type.name} : {act.subject}"[:200]
        if link is None:
            ev = create_event(actor=act.owner, entity_id=act.entity_id, title=title, start=start, end=end,
                              description=_text(act))
            return Link.objects.create(entity_id=act.entity_id, activity=act, event=ev)
        ev = link.event
        if (ev.start, ev.end, ev.title) != (start, end, title):
            update_event(actor=act.owner, event=ev, changes={"start": start, "end": end, "title": title})
        if link.error:
            link.error = ""
            link.save(update_fields=["error"])
        return link
    except Exception as e:  # noqa: BLE001 — RG04
        if link:
            link.error = str(getattr(e, "message_dict", e))[:300]
            link.save(update_fields=["error"])
        return link


@receiver(post_save, sender="omni_crm.Activity")
def _on_activity(sender, instance, **_):
    if is_enabled("crm_calendar_sync", instance.entity_id):
        sync(instance)


def on_event_changed(event: str, payload: dict) -> None:
    import uuid
    try:
        eid = uuid.UUID(str(payload.get("event_id")))
    except (TypeError, ValueError):
        return  # not a calendar event of this module
    link = Link.objects.filter(event_id=eid).select_related("activity", "event").first()
    if link is None:
        return
    act, ev = link.activity, link.event
    if act.status != "planned":
        return
    if event.endswith("cancelled") or ev.status == "cancelled":
        from modules.crm.workflows import activity_flow
        try:
            activity_flow.run(act, "cancel", actor=act.owner, data={"reason": "Annulé dans l'agenda"})
        except Exception as e:  # noqa: BLE001
            Link.objects.filter(pk=link.pk).update(error=str(e)[:300])
        return
    local = timezone.localtime(ev.start)
    minutes = int((ev.end - ev.start).total_seconds() // 60)
    new = {"due_on": local.date(), "due_time": local.time().replace(microsecond=0), "duration_minutes": minutes}
    if any(getattr(act, k) != v for k, v in new.items()):
        type(act).objects.filter(pk=act.pk).update(**new)
