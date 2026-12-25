import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from modules.contracts import services as contracts
from modules.contracts.models import Contract, ContractType
from modules.funeral import services as s
from modules.funeral.models import CeremonyPlace
from omni.sector import RuleError
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


def test_file_ceremony_pre_need_invoice():
    w = shop_world()
    family = w.contact("Famille")
    plan = Contract.objects.create(entity=w.entity, type=ContractType.objects.create(entity=w.entity, code="prev",
                                                                                     name="Prévoyance"),
                                   party=family, title="Prévoyance obsèques", amount=300000,
                                   start_date=dt.date(2020, 1, 1), end_date=dt.date(2040, 1, 1))
    contracts.sign(plan)
    with pytest.raises(RuleError):
        s.open_file(family_contact=family, deceased_name="X", death_date=dt.date.today() + dt.timedelta(days=2))
    f = s.open_file(family_contact=family, deceased_name="Jean", death_date=dt.date.today(), pre_need_contract=plan)
    s.add_service(f, product=w.product("Cercueil", price="400000"))
    s.add_service(f, product=w.product("Corbillard", price="100000", kind="service", cost=None))
    room = CeremonyPlace.objects.create(entity=w.entity, name="Salon 1")
    t = timezone.now() + dt.timedelta(days=1)
    s.schedule_ceremony(file=f, kind="viewing", place=room, start=t, end=t + dt.timedelta(hours=3))
    with pytest.raises(RuleError):           # gap 60 min
        s.schedule_ceremony(file=f, kind="religious", place=room, start=t + dt.timedelta(hours=3, minutes=30),
                            end=t + dt.timedelta(hours=5))
    s.invoice(f)
    plan.refresh_from_db()
    assert f.invoice.total == Decimal("500000.00") and f.invoice.balance == Decimal("200000.00")
    assert plan.consumed == Decimal("300000.00")
    with pytest.raises(RuleError):
        s.add_service(f, product=w.product("Fleurs"))
    with pytest.raises(RuleError):
        s.close(f)
