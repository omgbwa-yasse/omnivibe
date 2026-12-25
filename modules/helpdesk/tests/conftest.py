"""A ministry: a support team (manager, agent), an asset manager, two employees, an outsider."""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from rest_framework.test import APIClient

from modules.helpdesk import defaults
from modules.helpdesk import permissions as P
from modules.helpdesk.models import AssetType, TicketCategory
from modules.helpdesk.services import tickets
from omni.core.models import Grant
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder


@pytest.fixture
def office(db):
    ent = EntityFactory(name="Ministère des Finances", code="MINFI")
    other = EntityFactory(name="Ministère de la Santé", code="MINSANTE")
    it = UnitFactory(entity=ent, name="Support informatique")
    hr = UnitFactory(entity=ent, name="Ressources humaines")
    other_unit = UnitFactory(entity=other, name="Informatique")
    defaults.install(ent)
    defaults.install(other)
    TicketCategory.objects.filter(entity=ent).update(team=it)

    manager = holder(PositionFactory(unit=it, title="Responsable support"), P.SUBMIT, P.VIEW, P.HANDLE, P.ASSIGN,
                     P.REPORT, P.ADMIN)
    agent = holder(PositionFactory(unit=it, title="Technicien support"), P.SUBMIT, P.VIEW, P.HANDLE,
                   scope=Grant.Scope.UNIT)
    keeper = holder(PositionFactory(unit=it, title="Gestionnaire du parc"), P.SUBMIT, P.MANAGE_ASSETS,
                    P.MANAGE_LICENSES)
    alice = holder(PositionFactory(unit=hr, title="Chargée RH"), P.SUBMIT)
    bob = holder(PositionFactory(unit=hr, title="Assistant RH"), P.SUBMIT)
    outsider = holder(PositionFactory(unit=other_unit, title="Agent santé"), *P.ALL)
    hardware = TicketCategory.objects.get(entity=ent, code="hardware")
    laptop = AssetType.objects.get(entity=ent, code="laptop")

    def ticket(actor=None, **kw):
        kw.setdefault("title", "Mon ordinateur ne démarre plus")
        kw.setdefault("category_id", hardware.id)
        return tickets.create_ticket(actor=actor or alice, entity_id=kw.pop("entity_id", ent.id), **kw)

    return SimpleNamespace(ent=ent, other=other, it=it, hr=hr, manager=manager, agent=agent, keeper=keeper,
                           alice=alice, bob=bob, outsider=outsider, hardware=hardware, laptop=laptop, ticket=ticket)


def api_as(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client
