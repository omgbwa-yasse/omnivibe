import datetime as dt

import pytest

from modules.leisure_park import services as s
from modules.leisure_park.models import Attraction, ParkTicketType
from omni.sector import RuleError
from omni.sector_testing import shop_world
from omni.sector_testing_pos import open_till

pytestmark = pytest.mark.django_db


def test_tickets_entry_and_queue():
    w = shop_world()
    tt = ParkTicketType.objects.create(entity=w.entity, name="Journée", product=w.product("Entrée", price="5000",
                                                                                           kind="service", cost=None))
    t, = s.sell(session=open_till(w), items=[{"ticket_type": tt}], payments=[{"method": "cash", "amount": 5000}])
    assert s.enter(entity=w.entity, code=t.code).granted
    assert not s.enter(entity=w.entity, code=t.code).granted
    tomorrow, = s.sell(session=t.pos_order.session, items=[{"ticket_type": tt}], valid_on=dt.date.today()
                       + dt.timedelta(days=1), payments=[{"method": "cash", "amount": 5000}])
    assert "valable" in s.enter(entity=w.entity, code=tomorrow.code).reason
    ride = Attraction.objects.create(entity=w.entity, name="Grand huit", capacity_per_cycle=4, cycle_minutes=5,
                                     min_height_cm=120)
    with pytest.raises(RuleError):
        s.join_queue(attraction=ride, ticket_code=t.code, height_cm=110)
    q1 = s.join_queue(attraction=ride, ticket_code="A", party_size=3, height_cm=150)
    q2 = s.join_queue(attraction=ride, ticket_code="B", party_size=2, height_cm=150)
    assert q2.slot - q1.slot == dt.timedelta(minutes=5)
    assert s.call_due(ride) == 1
