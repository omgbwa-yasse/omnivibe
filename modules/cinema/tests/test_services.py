import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from modules.cinema import services as s
from modules.cinema.models import Hall, Show
from omni.sector import RuleError
from omni.sector_testing import shop_world
from omni.sector_testing_pos import open_till

pytestmark = pytest.mark.django_db


def test_schedule_and_sell_seats():
    w = shop_world()
    hall = Hall.objects.create(entity=w.entity, name="Salle 1", rows=2, seats_per_row=3, disabled_seats=["A3"],
                               premium_rows=["B"])
    film = Show.objects.create(entity=w.entity, title="Film", duration_minutes=120)
    start = timezone.now() + dt.timedelta(days=1)
    sc = s.schedule(show=film, hall=hall, start=start, price=3000, premium_price=5000)
    with pytest.raises(RuleError):           # 120 min + 15 min cleaning
        s.schedule(show=film, hall=hall, start=start + dt.timedelta(minutes=130), price=3000)
    till = open_till(w)
    with pytest.raises(RuleError):
        s.sell_seats(sc, seats=["A3"], session=till, payments=[{"method": "cash", "amount": 3000}])
    tickets = s.sell_seats(sc, seats=["A1", "B1"], session=till, payments=[{"method": "cash", "amount": 10000}],
                           concessions=[{"label": "Popcorn", "unit_price": 1500}])
    assert [t.price for t in tickets] == [Decimal("3000"), Decimal("5000")]
    with pytest.raises(RuleError):
        s.sell_seats(sc, seats=["A1"], session=till, payments=[{"method": "cash", "amount": 3000}])
    assert s.fill_rate(sc) == 40 and "A1" not in s.free_seats(sc)
