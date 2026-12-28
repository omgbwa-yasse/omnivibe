import datetime as dt

import pytest
from django.utils import timezone

from modules.appointments.models import Appointment, Availability, BookableService, Provider
from modules.website.testing import online_site, post
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db


def test_slots_then_booking():
    w = world("website")
    svc = BookableService.objects.create(entity=w.a, name="Coupe", duration_minutes=30, price=5000)
    pro = Provider.objects.create(entity=w.a, name="Mireille")
    pro.services.add(svc)
    day = timezone.localdate() + dt.timedelta(days=2)
    Availability.objects.create(entity=w.a, provider=pro, weekday=day.weekday(), start=dt.time(9), end=dt.time(11))
    site, c = online_site(w.a, [{"type": "booking", "data": {"title": "Rendez-vous"}}])
    html = c.get(
        f"/api/v1/s/{site.slug}/", {"service": svc.pk, "provider": pro.pk, "day": day.isoformat()}
    ).content.decode()
    assert "09:00" in html and "10:30" in html
    start = timezone.make_aware(dt.datetime.combine(day, dt.time(9, 30))).isoformat()
    r = post(
        c, site, "book", {"service": svc.pk, "provider": pro.pk, "start": start, "name": "Awa", "phone": "690000000"}
    )
    assert r.status_code == 200, r.content.decode()[-400:]
    assert Appointment.objects.get(provider=pro).contact.name == "Awa"
    r = post(c, site, "book", {"service": svc.pk, "provider": pro.pk, "start": start, "name": "Bob", "phone": "6"})
    assert r.status_code == 422  # slot taken (rules of module 11)
