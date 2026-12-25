import datetime as dt
from decimal import Decimal

import pytest

from modules.hotel import services as s
from modules.hotel.models import Room, RoomType
from omni.sector import RuleError
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


def test_reservation_stay_checkout():
    w = shop_world()
    rt = RoomType.objects.create(entity=w.entity, code="dbl", name="Double", capacity=2, nightly_rate=40000)
    room = Room.objects.create(entity=w.entity, number="101", room_type=rt)
    a, d = dt.date(2026, 5, 1), dt.date(2026, 5, 4)
    g = w.contact("Client")
    res = s.reserve(guest=g, room_type=rt, arrival=a, departure=d)
    with pytest.raises(RuleError):          # RG02 one room only
        s.reserve(guest=g, room_type=rt, arrival=dt.date(2026, 5, 3), departure=dt.date(2026, 5, 5))
    s.reserve(guest=g, room_type=rt, arrival=d, departure=dt.date(2026, 5, 6))   # same-day turnover ok
    with pytest.raises(RuleError):
        s.check_in(res, today=dt.date(2026, 4, 30))
    s.check_in(res, today=a)
    s.add_charge(res, label="Minibar", amount=5000)
    s.check_out(res)
    room.refresh_from_db()
    assert res.invoice.total == Decimal("125000.00") and room.housekeeping == "dirty" and not room.occupied
    s.mark_clean(room.tasks.get())
    room.refresh_from_db()
    assert room.housekeeping == "clean"
