import datetime as dt

import pytest
from django.utils import timezone

from modules.events import services as s
from modules.events.models import Event, EventVendor, RentalItem, TicketType
from omni.sector import RuleError
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


def test_ticketing_checkin_cancel_rental():
    w = shop_world()
    now = timezone.now()
    ev = Event.objects.create(entity=w.entity, name="Concert", venue="Palais", capacity=3,
                              start=now + dt.timedelta(days=5), end=now + dt.timedelta(days=5, hours=3))
    with pytest.raises(RuleError):
        s.publish(ev)
    tt = TicketType.objects.create(entity=w.entity, event=ev, name="Standard", price=5000, quota=10)
    s.publish(ev)
    buyer = w.contact()
    tickets = s.sell_tickets(ticket_type=tt, quantity=2, buyer=buyer)
    with pytest.raises(RuleError):           # capacity 3
        s.sell_tickets(ticket_type=tt, quantity=2)
    s.check_in(entity=w.entity, code=tickets[0].code.lower())
    with pytest.raises(RuleError):
        s.check_in(entity=w.entity, code=tickets[0].code)
    EventVendor.objects.create(entity=w.entity, event=ev, vendor=w.contact("Sono"), service="Sono", cost=4000,
                               confirmed=True)
    assert s.profit_and_loss(ev)["result"] == "6000.00"
    item = RentalItem.objects.create(entity=w.entity, name="Chapiteau", quantity_owned=2, price_per_day=50000)
    s.rent(item=item, customer=buyer, quantity=2, start_date=dt.date(2026, 7, 1), end_date=dt.date(2026, 7, 2))
    with pytest.raises(RuleError):
        s.rent(item=item, customer=buyer, quantity=1, start_date=dt.date(2026, 7, 2), end_date=dt.date(2026, 7, 3))
    s.cancel_event(ev)
    assert all(t.state in ("void", "used") for t in ev.ticket_types.get().tickets.all())
