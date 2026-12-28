"""training_fund: received ≤ approved ≤ requested ≤ cost."""
import pytest

from addons.training_fund import services as s
from addons.training_fund.models import Funding
from modules.attendance.tests.conftest import company  # noqa: F401
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_funding(company):  # noqa: F811
    f = Funding.objects.create(entity=company.hq, funder="FNE", total_cost=1000, requested=1200)
    with pytest.raises(RuleError):
        s.submit(f)
    f.requested = 800
    s.submit(f)
    with pytest.raises(RuleError):
        s.approve(f, amount=900)
    s.approve(f, amount=600)
    s.receive(f, amount=400)
    with pytest.raises(RuleError):
        s.receive(f, amount=300)
    s.receive(f, amount=200)
    assert f.state == "paid" and f.left_to_pay == 400
