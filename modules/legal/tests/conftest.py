"""A company: head of legal, two lawyers (one scoped to the Paris office), finance, an employee, an outsider."""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from rest_framework.test import APIClient

from modules.contacts.models import Contact
from modules.legal import defaults
from modules.legal import permissions as P
from modules.legal.models import Jurisdiction, MatterType
from modules.legal.services import matters as svc
from omni.core.models import Grant
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder


@pytest.fixture
def co(db):
    ent = EntityFactory(name="Brasseries du Littoral", code="BDL")
    other = EntityFactory(name="Autre", code="AUT")
    legal = UnitFactory(entity=ent, name="Direction juridique")
    sales = UnitFactory(entity=ent, name="Ventes")
    defaults.install(ent)
    defaults.install(other)
    head = holder(PositionFactory(unit=legal, title="Directrice juridique"), *P.ALL)
    lawyer = holder(PositionFactory(unit=legal, title="Juriste"), P.REQUEST, P.HANDLE, P.VIEW)
    sales_lawyer = holder(PositionFactory(unit=sales, title="Juriste commercial"), P.REQUEST, P.HANDLE, P.VIEW,
                          scope=Grant.Scope.UNIT)
    finance = holder(PositionFactory(unit=legal, title="DAF"), P.REQUEST, P.VIEW, P.REPORT)
    employee = holder(PositionFactory(unit=sales, title="Commercial"), P.REQUEST)
    outsider = holder(PositionFactory(unit=UnitFactory(entity=other, name="X")), *P.ALL)
    opponent = Contact.objects.create(entity=ent, kind="company", name="Distrib SA")
    counsel = Contact.objects.create(entity=ent, kind="person", name="Me Ekotto")
    lit = MatterType.objects.get(entity=ent, code="litigation")
    court = Jurisdiction.objects.get(entity=ent, code="commercial")

    def matter(actor=None, **kw):
        kw.setdefault("title", "Distrib SA c/ BDL — factures impayées")
        kw.setdefault("type_id", lit.id)
        return svc.open_matter(actor=actor or lawyer, entity_id=kw.pop("entity_id", ent.id), **kw)

    return SimpleNamespace(ent=ent, other=other, legal=legal, sales=sales, head=head, lawyer=lawyer,
                           sales_lawyer=sales_lawyer, finance=finance, employee=employee, outsider=outsider,
                           opponent=opponent, counsel=counsel, lit=lit, court=court, matter=matter)


def api_as(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


@pytest.fixture(autouse=True)
def english():
    """Messages are asserted in English; the French catalogue has its own test."""
    from django.utils import translation
    with translation.override("en"):
        yield
