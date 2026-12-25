import datetime as dt

import pytest
from django.utils import timezone

from modules.appointments import services as s
from modules.appointments.models import Availability, BookableService, Provider
from omni.sector import RuleError
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


def test_booking_rules():
    w = shop_world()
    svc = BookableService.objects.create(entity=w.entity, name="Coupe", duration_minutes=60)
    pr = Provider.objects.create(entity=w.entity, name="Awa")
    pr.services.add(svc)
    day = timezone.localdate() + dt.timedelta(days=7)
    Availability.objects.create(entity=w.entity, provider=pr, weekday=day.weekday(), start=dt.time(9),
                                end=dt.time(17))
    at = timezone.make_aware(dt.datetime.combine(day, dt.time(10)))
    a = s.book(provider=pr, service=svc, contact=w.contact(), start=at)
    with pytest.raises(RuleError):          # RG02
        s.book(provider=pr, service=svc, contact=w.contact(), start=at + dt.timedelta(minutes=30))
    with pytest.raises(RuleError):          # RG01
        s.book(provider=pr, service=svc, contact=w.contact(), start=at.replace(hour=20))
    assert at not in s.free_slots(provider=pr, service=svc, day=day)
    s.cancel(a, reason="malade")
    assert at in s.free_slots(provider=pr, service=svc, day=day)
