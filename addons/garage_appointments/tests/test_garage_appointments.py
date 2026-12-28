import datetime as dt

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from addons.garage_appointments import services as s
from addons.garage_appointments.models import OnlineBooking
from addons.portal.forms import submit
from modules.garage.tests.test_garage import w  # noqa: F401
from omni.core.settings import set_setting
from omni.testing import UserFactory

pytestmark = pytest.mark.django_db


def test_book_online(w, monkeypatch):  # noqa: F811
    monkeypatch.setattr(s, "is_enabled", lambda *a: True)
    set_setting("garage_appointments", "capacity", 1, actor=UserFactory(is_superuser=True), target_id=w.a.pk)
    day = timezone.localdate() + dt.timedelta(days=1)
    if day.weekday() == 6:
        day += dt.timedelta(days=1)
    free = s.slots(w.a.id, day)
    assert free and timezone.localtime(free[0]).hour == 8
    msg = submit(s.FORM, w.customer, {"vehicle": str(w.car.pk), "slot": free[0].isoformat(), "request": "Vidange"})
    assert "Rendez-vous" in msg and OnlineBooking.objects.count() == 1
    assert free[0] not in s.slots(w.a.id, day)
    with pytest.raises(ValidationError):
        submit(s.FORM, w.customer, {"vehicle": str(w.car.pk), "slot": free[0].isoformat()})
    assert s.section(w.customer)[0]["rows"]
    assert s.remind(today=day - dt.timedelta(days=1)) == 1

