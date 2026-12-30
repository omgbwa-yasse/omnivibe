"""Add-on public_tenders_contracts: one entry in the register (RG01), each signed amendment once (RG02)."""
import datetime as dt
from decimal import Decimal as D

import pytest

from addons.public_tenders_contracts import services as pc
from modules.contracts.models import Contract as Entry
from modules.public_tenders.models import Amendment, Buyer, RuleSet
from modules.public_tenders.tests.test_public_tenders import contract, refused
from omni.testing import contact
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db


def test_register_and_amendments():
    x = world("public_tenders", "public_tenders_contracts")
    x.buyer = Buyer.objects.create(entity=x.a, name="Commune")
    x.rules = RuleSet.objects.get(entity=x.a, code="CM")
    c = contract(x, signed_on=dt.date(2027, 1, 5))
    refused("RG01", pc.register_contract, c, x.manager)
    x.buyer.contact = contact(x.a)
    x.buyer.save()
    r = pc.register_contract(c, x.manager)
    e = Entry.objects.get()
    assert (e.state, e.amount, e.type.code, e.party) == ("active", D(1000000), "marche-public", x.buyer.contact)
    assert pc.register_contract(c, x.manager) == r
    a = Amendment.objects.create(entity=x.a, contract=c, title="Avenant", amount_change=D(5000), created_by=x.manager)
    assert not e.amendments.exists()
    a.signed_on = dt.date(2027, 2, 1)
    a.save()
    a.save()
    e.refresh_from_db()
    assert e.amount == D(1005000) and e.amendments.count() == 1
