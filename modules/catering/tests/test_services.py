import datetime as dt
from decimal import Decimal

import pytest

from modules.catering import services as s
from modules.catering.models import Equipment, EquipmentBooking, EventQuote, QuoteMenuLine
from omni.sector import RuleError
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


def test_quote_equipment_delivery_return():
    w = shop_world()
    day = dt.date(2026, 6, 6)
    chairs = Equipment.objects.create(entity=w.entity, name="Chaise", quantity_owned=100, rental_price=200,
                                      replacement_price=5000)
    c = w.contact()

    def quote(n):
        q = EventQuote.objects.create(entity=w.entity, customer=c, event_name="Mariage", event_date=day,
                                      address="Bastos", guests=n)
        QuoteMenuLine.objects.create(entity=w.entity, quote=q, product=w.product("Buffet", kind="service"),
                                     unit_price=8000)
        EquipmentBooking.objects.create(entity=w.entity, quote=q, equipment=chairs, quantity=n)
        return q

    q1 = s.accept(quote(80))
    assert q1.total == Decimal("656000.00") and q1.deposit_invoice.total == Decimal("328000.00")
    with pytest.raises(RuleError):
        s.accept(quote(30))
    assert s.production_sheet(q1)[0]["portions"] == "80.000"
    s.deliver(q1)
    booking = q1.equipment.get()
    s.return_equipment(q1, returned={booking.pk: 78})
    assert q1.state == "closed"
