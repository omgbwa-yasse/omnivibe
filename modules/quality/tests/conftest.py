"""A company: a quality manager, a verifier, the owner of the purchasing process, two employees, an outsider."""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from rest_framework.test import APIClient

from modules.quality import defaults
from modules.quality import permissions as P
from modules.quality.models import NcCategory, Process
from modules.quality.services import nonconformities as ncs
from omni.core.models import Grant
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder


@pytest.fixture
def co(db):
    ent = EntityFactory(name="Brasseries du Littoral", code="BDL")
    other = EntityFactory(name="Autre société", code="AUT")
    qa = UnitFactory(entity=ent, name="Qualité")
    buying = UnitFactory(entity=ent, name="Achats")
    plant = UnitFactory(entity=ent, name="Production")
    defaults.install(ent)
    defaults.install(other)
    manager = holder(PositionFactory(unit=qa, title="Responsable qualité"), P.DECLARE, P.VIEW, P.HANDLE, P.MANAGE,
                     P.VERIFY, P.REVIEW, P.REPORT, P.ADMIN)
    verifier = holder(PositionFactory(unit=qa, title="Auditeur qualité"), P.DECLARE, P.VIEW, P.VERIFY, P.REPORT)
    buyer = holder(PositionFactory(unit=buying, title="Chef des achats"), P.DECLARE)
    alice = holder(PositionFactory(unit=plant, title="Opératrice"), P.DECLARE)
    bob = holder(PositionFactory(unit=plant, title="Opérateur"), P.DECLARE)
    plant_viewer = holder(PositionFactory(unit=plant, title="Chef d'atelier"), P.DECLARE, P.VIEW,
                          scope=Grant.Scope.UNIT)
    outsider = holder(PositionFactory(unit=UnitFactory(entity=other, name="QA")), *P.ALL)
    purchasing = Process.objects.get(entity=ent, code="S01")
    purchasing.owner, purchasing.unit = buyer, buying
    purchasing.save()
    production = Process.objects.get(entity=ent, code="R02")
    production.unit = plant
    production.save()
    product = NcCategory.objects.get(entity=ent, code="product")      # major by default
    service = NcCategory.objects.get(entity=ent, code="service")      # minor

    def nc(actor=None, **kw):
        kw.setdefault("title", "Bouteilles mal capsulées")
        return ncs.create_nonconformity(actor=actor or alice, entity_id=kw.pop("entity_id", ent.id), **kw)

    return SimpleNamespace(ent=ent, other=other, qa=qa, buying=buying, plant=plant, manager=manager,
                           verifier=verifier, buyer=buyer, alice=alice, bob=bob, plant_viewer=plant_viewer,
                           outsider=outsider, purchasing=purchasing, production=production, product=product,
                           service=service, nc=nc)


def api_as(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client
