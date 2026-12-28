"""budgets_public_sector: chain, amounts, separation of functions."""
import pytest

from addons.budgets_public_sector import services as s
from addons.budgets_public_sector.models import Expenditure
from modules.budgets import services as bud
from modules.budgets.tests.conftest import b, in_force  # noqa: F401
from omni.sector import RuleError
from omni.testing import UserFactory

pytestmark = pytest.mark.django_db


def test_chain(b):  # noqa: F811
    in_force(b)
    c = bud.commit(actor=b.officer, line=b.rent, amount="300000", label="Loyer T1", supplier="SCI")
    e = Expenditure.objects.create(entity=b.entity, commitment=c)
    control, officer, accountant = UserFactory(), UserFactory(), UserFactory()
    s.visa(e, actor=control)
    with pytest.raises(RuleError):
        s.liquidate(e, actor=officer, amount=400000)
    s.liquidate(e, actor=officer, amount=250000)
    with pytest.raises(RuleError):
        s.order(e, actor=control)                           # RG04
    s.order(e, actor=officer)
    assert e.order_number.startswith("OP-") and e.number.startswith("DEP-")
    with pytest.raises(RuleError):
        s.pay(e, actor=officer)                             # RG04
    with pytest.raises(RuleError):
        s.pay(e, actor=accountant, amount=300000)
    s.pay(e, actor=accountant)
    assert e.stage == "paid" and e.paid == 250000
