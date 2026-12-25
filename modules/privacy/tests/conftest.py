"""A company: two DPOs, an HR correspondent who handles requests, the HR manager (processing owner), an employee,
management, an outsider."""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from rest_framework.test import APIClient

from modules.privacy import defaults
from modules.privacy import permissions as P
from modules.privacy.models import DataCategory
from modules.privacy.services import registry as reg
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder


@pytest.fixture
def co(db):
    ent = EntityFactory(name="Brasseries du Littoral", code="BDL")
    other = EntityFactory(name="Autre", code="AUT")
    legal = UnitFactory(entity=ent, name="Conformité")
    hr = UnitFactory(entity=ent, name="Ressources humaines")
    defaults.install(ent)
    defaults.install(other)
    dpo = holder(PositionFactory(unit=legal, title="DPO"), *P.ALL)
    dpo2 = holder(PositionFactory(unit=legal, title="DPO adjoint"), *P.ALL)
    correspondent = holder(PositionFactory(unit=hr, title="Correspondant RGPD"), P.VIEW, P.HANDLE, P.DECLARE)
    hr_head = holder(PositionFactory(unit=hr, title="DRH"), P.DECLARE)
    employee = holder(PositionFactory(unit=hr, title="Assistant"), P.DECLARE)
    management = holder(PositionFactory(unit=legal, title="DG"), P.VIEW, P.REPORT)
    outsider = holder(PositionFactory(unit=UnitFactory(entity=other, name="X")), *P.ALL)
    cat = {c.code: c for c in DataCategory.objects.filter(entity=ent)}

    def processing(**kw):
        kw.setdefault("name", "Gestion de la paie")
        kw.setdefault("legal_basis", "legal_obligation")
        kw.setdefault("purpose", "Payer les salaires et déclarer les cotisations")
        kw.setdefault("retention", "5 ans après la fin du contrat")
        kw.setdefault("category_ids", [cat["identity"].id, cat["financial"].id])
        kw.setdefault("unit_id", hr.id)
        kw.setdefault("owner_id", hr_head.pk)
        return reg.create_processing(actor=kw.pop("actor", dpo), entity_id=kw.pop("entity_id", ent.id), **kw)

    return SimpleNamespace(ent=ent, other=other, hr=hr, dpo=dpo, dpo2=dpo2, correspondent=correspondent,
                           hr_head=hr_head, employee=employee, management=management, outsider=outsider, cat=cat,
                           processing=processing)


def api_as(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    client.credentials(HTTP_ACCEPT_LANGUAGE="en")
    return client


@pytest.fixture(autouse=True)
def english():
    """Messages are asserted in English; the French catalogue has its own test."""
    from django.utils import translation
    with translation.override("en"):
        yield
