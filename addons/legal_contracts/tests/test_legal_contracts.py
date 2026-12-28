import datetime as dt

import pytest

from addons.legal_contracts import services as s
from addons.legal_contracts.models import Link
from modules.contracts.models import Contract, ContractType
from modules.legal.tests.conftest import co  # noqa: F401
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_link_and_dispute_flag(co, django_capture_on_commit_callbacks):  # noqa: F811
    t = ContractType.objects.create(entity=co.ent, code="supply", name="Fourniture")
    c = Contract.objects.create(entity=co.ent, type=t, party=co.opponent, title="Distribution 2026",
                                start_date=dt.date(2026, 1, 1))
    m = co.matter()
    with django_capture_on_commit_callbacks(execute=True):
        Link.objects.create(entity=co.ent, matter=m, contract=c)
    assert s.disputed(c)
    from modules.legal.models import Matter
    Matter.objects.filter(pk=m.pk).update(status="cancelled")
    assert not s.disputed(c)
    t2 = ContractType.objects.create(entity=co.other, code="x", name="X")
    from modules.contacts.models.contact import Contact
    other = Contract.objects.create(entity=co.other, type=t2, title="Autre", start_date=dt.date(2026, 1, 1),
                                    party=Contact.objects.create(entity=co.other, kind="company", name="Y"))
    with pytest.raises(RuleError):
        Link.objects.create(entity=co.ent, matter=m, contract=other)
