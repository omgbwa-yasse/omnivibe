import datetime as dt

import pytest

from modules.contracts import services as s
from modules.contracts.models import Contract, ContractType
from omni.sector import RuleError
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


def test_lifecycle():
    w = shop_world()
    t = ContractType.objects.create(entity=w.entity, code="prev", name="Prévoyance", default_months=12)
    c = Contract.objects.create(entity=w.entity, type=t, party=w.contact(), title="Contrat", amount=500000,
                                start_date=dt.date(2026, 1, 1))
    s.sign(c)
    assert c.number and c.end_date == dt.date(2026, 12, 31)
    s.consume(c, amount=300000)
    with pytest.raises(RuleError):
        s.consume(c, amount=300000)
    s.renew(c)
    assert c.end_date == dt.date(2027, 12, 31)
    with pytest.raises(RuleError):
        s.terminate(c, reason="")
    s.terminate(c, reason="Décès de l'assuré")
    assert c.state == "terminated"
