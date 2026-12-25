import datetime as dt

import pytest

from modules.memberships import services as s
from modules.memberships.models import MembershipCategory
from omni.sector import RuleError
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


def test_join_pay_and_standing():
    w = shop_world()
    cat = MembershipCategory.objects.create(entity=w.entity, code="senior", name="Senior", dues_amount=20000,
                                            min_age=18)
    c = w.contact()
    with pytest.raises(RuleError):
        s.join(contact=c, category=cat, birth_date=dt.date.today().replace(year=dt.date.today().year - 10))
    m = s.join(contact=c, category=cat, pay=True)
    assert m.number and s.is_in_good_standing(m)
    with pytest.raises(RuleError):
        s.join(contact=c, category=cat)
    assert not s.is_in_good_standing(m, on=m.paid_until + dt.timedelta(days=60))
