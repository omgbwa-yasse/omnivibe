import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from modules.appointments.models import Availability, BookableService, Provider
from modules.beauty_salon import services as s
from modules.beauty_salon.models import Package, Stylist, Treatment
from omni.sector import RuleError
from omni.sector_testing import shop_world
from omni.sector_testing_pos import open_till

pytestmark = pytest.mark.django_db


def test_package_then_till_and_commission():
    w = shop_world()
    svc = BookableService.objects.create(entity=w.entity, name="Massage", duration_minutes=60)
    tr = Treatment.objects.create(entity=w.entity, service=svc, product=w.product("Massage", price="20000",
                                                                                   kind="service", cost=None))
    pr = Provider.objects.create(entity=w.entity, name="Inès")
    pr.services.add(svc)
    st = Stylist.objects.create(entity=w.entity, provider=pr, commission_percent=15)
    day = timezone.localdate() + dt.timedelta(days=3)
    Availability.objects.create(entity=w.entity, provider=pr, weekday=day.weekday(), start=dt.time(8), end=dt.time(18))
    c = w.contact()
    s.sell_package(package=Package.objects.create(entity=w.entity, name="5 massages", treatment=tr, sessions=1,
                                                  price=80000), customer=c)
    at = timezone.make_aware(dt.datetime.combine(day, dt.time(9)))
    v1 = s.complete_visit(appointment=s.book(stylist=st, treatment=tr, customer=c, start=at))
    assert v1.paid_with_package is not None and v1.commission == Decimal("3000.00")
    a2 = s.book(stylist=st, treatment=tr, customer=c, start=at + dt.timedelta(hours=2))
    with pytest.raises(RuleError):
        s.complete_visit(appointment=a2)
    s.complete_visit(appointment=a2, session=open_till(w), payments=[{"method": "cash", "amount": 20000}])
    assert s.commissions(w.entity, day - dt.timedelta(days=10), day + dt.timedelta(days=10))[0]["visits"] == 2
