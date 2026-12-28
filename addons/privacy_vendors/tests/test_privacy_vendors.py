import datetime as dt

import pytest

from addons.privacy_vendors import services as s
from addons.privacy_vendors.models import Review, Vendor
from modules.privacy.models import Processing
from modules.privacy.tests.conftest import co  # noqa: F401
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_approval_review_and_alerts(co):  # noqa: F811
    p = Processing.objects.create(entity=co.ent, number="T1", name="Paie", legal_basis="contract", status="active")
    v = Vendor.objects.create(entity=co.ent, name="CloudPaie", service="Hébergement", country="FR")
    v.processings.add(p)
    with pytest.raises(RuleError, match="agreement"):
        s.approve(v)
    v.dpa_signed_on = dt.date(2026, 1, 5)
    with pytest.raises(RuleError, match="safeguard"):
        s.approve(v)
    v.safeguard = "Clauses contractuelles types"
    s.approve(v)
    p.refresh_from_db()
    assert v.state == "approved" and "CloudPaie" in p.processors
    Review.objects.create(entity=co.ent, vendor=v, date=dt.date(2026, 6, 1), verdict="reserves")
    v.refresh_from_db()
    assert v.next_review_on == dt.date(2026, 12, 1)
    assert s.alerts(today=dt.date(2027, 1, 1)) == 1
    Review.objects.create(entity=co.ent, vendor=v, date=dt.date(2026, 7, 1), verdict="ko")
    v.refresh_from_db()
    assert v.state == "suspended"
