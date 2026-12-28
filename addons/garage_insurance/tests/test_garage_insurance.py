import datetime as dt
from decimal import Decimal as D

import pytest

from addons.garage_insurance import services as s
from addons.garage_insurance.models import Claim
from modules.garage import services as g
from modules.garage.tests.test_garage import part, run, w, work_done  # noqa: F401
from omni.core.errors import InvalidTransition
from omni.sector import RuleError
from omni.testing import contact

pytestmark = pytest.mark.django_db


def test_claim_split_invoicing(w, django_capture_on_commit_callbacks):  # noqa: F811
    insurer = contact(w.a, "AXA Cameroun")
    c = Claim.objects.create(order=w.order, insurer=insurer, policy_number="POL-1", loss_date=dt.date(2026, 12, 1))
    assert c.number.startswith("SIN-")
    with pytest.raises(InvalidTransition):
        s.agree(c, amount="1000")                                   # not assessed yet
    s.assess(c, expert="Cabinet Ngando", assessed_on=dt.date(2026, 12, 3), amount="20000")
    with pytest.raises(RuleError):
        s.agree(c, amount="30000")
    s.agree(c, amount="15000")
    c.deductible = D("5000")
    c.save()
    part(w, w.filter, 1)
    o = work_done(w)
    g.quality_check(o, w.controller, {"passed": True})
    with django_capture_on_commit_callbacks(execute=True):
        o = run(o, "deliver", w.manager)
    c.refresh_from_db()
    assert c.state == "settled" and s.share(c) == D("10000")
    assert c.customer_credit.total == D("10000") and c.insurer_invoice.customer == insurer
    assert c.insurer_invoice.total >= D("10000")
