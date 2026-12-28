import datetime as dt

import pytest
from django.utils import timezone

from modules.events.models import Event, Ticket, TicketType
from modules.website.testing import online_site, post
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db


def test_register_free_event():
    w = world("website")
    start = timezone.now() + dt.timedelta(days=5)
    ev = Event.objects.create(
        entity=w.a,
        name="Salon de l'emploi",
        venue="Douala",
        start=start,
        end=start + dt.timedelta(hours=6),
        capacity=3,
        state="published",
    )
    tt = TicketType.objects.create(entity=w.a, event=ev, name="Visiteur", price=0, quota=2)
    site, c = online_site(w.a, [{"type": "events", "data": {"title": "Agenda"}}])
    assert "Salon de l" in c.get(f"/api/v1/s/{site.slug}/").content.decode()
    r = post(c, site, "register_event", {"ticket_type": tt.pk, "quantity": "2", "name": "Awa", "phone": "6"})
    assert r.status_code == 200 and Ticket.objects.filter(ticket_type=tt).count() == 2
    r = post(c, site, "register_event", {"ticket_type": tt.pk, "quantity": "1", "name": "Bob", "phone": "7"})
    assert r.status_code == 422  # quota of module 59
