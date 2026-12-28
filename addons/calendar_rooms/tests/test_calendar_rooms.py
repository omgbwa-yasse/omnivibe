

import pytest

from addons.calendar_rooms import services as s
from addons.calendar_rooms.models import Booking, Resource
from modules.calendar.services import calendar as cal
from modules.calendar.tests.conftest import at, hall  # noqa: F401
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_booking_rules(hall):  # noqa: F811
    room = Resource.objects.create(entity=hall.entity, name="Salle des fêtes", capacity=10)
    e1 = hall.make()
    b = Booking.objects.create(entity=hall.entity, resource=room, event=e1, attendees=8)
    assert b.state == "confirmed"
    e1.refresh_from_db()
    assert e1.location == "Salle des fêtes"
    e2 = hall.make(actor=hall.mayor, start=at(1, 10, 30))
    with pytest.raises(RuleError, match="already booked"):
        Booking.objects.create(entity=hall.entity, resource=room, event=e2)
    with pytest.raises(RuleError, match="10"):
        Booking.objects.create(entity=hall.entity, resource=room, event=hall.make(start=at(2, 9)), attendees=30)
    s.on_event_cancelled("calendar.event_cancelled", {"event_id": str(e1.pk)})
    b.refresh_from_db()
    assert b.state == "cancelled" and s.free(room, e2.start, e2.end)


def test_protected_resource_and_move(hall):  # noqa: F811
    car = Resource.objects.create(entity=hall.entity, name="Pick-up", kind="vehicle", needs_approval=True,
                                  approver=hall.sg)
    e1, e2 = hall.make(), hall.make(actor=hall.mayor, start=at(3, 10))
    b1 = Booking.objects.create(entity=hall.entity, resource=car, event=e1)
    assert b1.state == "requested"
    with pytest.raises(RuleError):
        s.confirm(b1, actor=hall.mayor)
    s.confirm(b1, actor=hall.sg)
    Booking.objects.create(entity=hall.entity, resource=car, event=e2)
    cal.update_event(actor=hall.sg, event=e1, changes={"start": at(3, 10), "end": at(3, 11)})
    s.on_event_updated("calendar.event_updated", {"event_id": str(e1.pk)})
    b1.refresh_from_db()
    assert b1.state == "refused"

