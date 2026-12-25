import datetime as dt

import pytest

from modules.subscriptions import services as s
from modules.subscriptions.models import Plan
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


def test_subscribe_bill_renew_cancel():
    w = shop_world()
    plan = Plan.objects.create(entity=w.entity, code="m", name="Mensuel", price=15000, access_tags=["gym"])
    c = w.contact()
    sub = s.subscribe(contact=c, plan=plan, start=dt.date(2026, 1, 1))
    assert sub.current_period_end == dt.date(2026, 1, 31) and sub.last_invoice.total == 15000
    s.renew(sub)
    assert sub.current_period_end == dt.date(2026, 2, 28)
    s.cancel(sub, reason="déménagement")
    assert s.is_active(sub, on=dt.date(2026, 2, 10)) and not s.is_active(sub, on=dt.date(2026, 3, 2))
    assert s.active_for(c, "gym", on=dt.date(2026, 2, 1)) == sub
