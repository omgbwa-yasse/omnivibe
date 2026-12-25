import datetime as dt

import pytest
from django.utils import timezone

from modules.gym import services as s
from modules.gym.models import AccessCard, Coach, GymClass
from modules.subscriptions import services as subs
from modules.subscriptions.models import Plan
from omni.sector import RuleError
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


def test_access_and_classes():
    w = shop_world()
    c, other = w.contact("Abonné"), w.contact("Sans droit")
    AccessCard.objects.create(entity=w.entity, contact=c, code="C1")
    AccessCard.objects.create(entity=w.entity, contact=other, code="C2")
    assert not s.check_access(entity=w.entity, card_code="C1").granted
    subs.subscribe(contact=c, plan=Plan.objects.create(entity=w.entity, code="m", name="Mensuel", price=20000,
                                                       access_tags=["gym"]))
    assert s.check_access(entity=w.entity, card_code="C1").granted
    assert s.check_access(entity=w.entity, card_code="XX").reason == "carte inconnue ou désactivée"
    gc = GymClass.objects.create(entity=w.entity, name="Yoga", capacity=1, start=timezone.now() + dt.timedelta(days=1),
                                 coach=Coach.objects.create(entity=w.entity, contact=w.contact("Coach")))
    b = s.book_class(gym_class=gc, contact=c)
    with pytest.raises(RuleError):
        s.book_class(gym_class=gc, contact=other)
    assert b.state == "booked"
