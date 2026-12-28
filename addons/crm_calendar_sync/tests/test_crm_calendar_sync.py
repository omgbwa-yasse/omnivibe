import datetime as dt

import pytest
from django.utils import timezone

from addons.crm_calendar_sync import services as s
from addons.crm_calendar_sync.models import Link
from modules.calendar import permissions as CP
from modules.crm.models import Activity, ActivityType, Lead
from omni.core.models import Grant
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db


def test_activity_to_event_and_back(monkeypatch):
    monkeypatch.setattr(s, "is_enabled", lambda *a: True)
    w = world("crm", "calendar")
    for p in CP.ALL:
        Grant.objects.get_or_create(user=w.manager, entity=w.a, permission=p)
    lead = Lead.objects.create(entity=w.a, title="Projet bureaux", contact_name="Paul")
    kind = ActivityType.objects.filter(entity=w.a).first() or ActivityType.objects.create(entity=w.a, code="rdv",
                                                                                          name="Rendez-vous")
    day = timezone.localdate() + dt.timedelta(days=2)
    act = Activity.objects.create(entity=w.a, type=kind, subject="Visite", due_on=day, due_time=dt.time(10, 0),
                                  duration_minutes=60, owner=w.manager, lead=lead)
    link = Link.objects.get(activity=act)
    assert link.event.title.endswith("Visite") and (link.event.end - link.event.start) == dt.timedelta(hours=60 / 60)
    act.due_time = dt.time(15, 0)
    act.save()
    link.event.refresh_from_db()
    assert timezone.localtime(link.event.start).hour == 15
    from modules.calendar.services.calendar import update_event
    ev = update_event(actor=w.manager, event=link.event, changes={"start": link.event.start + dt.timedelta(days=1),
                                                                   "end": link.event.end + dt.timedelta(days=1)})
    s.on_event_changed("calendar.event_updated", {"event_id": str(ev.pk)})
    act.refresh_from_db()
    assert act.due_on == day + dt.timedelta(days=1)
