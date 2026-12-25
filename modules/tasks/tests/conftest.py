"""A town hall with two units: an SG who sees everything, a head of unit, an agent, an outsider."""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from rest_framework.test import APIClient

from modules.tasks import permissions as P
from modules.tasks.services import task as svc
from omni.core.models import Grant
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder


@pytest.fixture
def office(db):
    hall = EntityFactory(name="Mairie de Douala 1er")
    other = EntityFactory(name="Mairie de Yaoundé 2e")
    sg = UnitFactory(entity=hall, name="Secrétariat général")
    tech = UnitFactory(entity=hall, name="Service technique")
    other_unit = UnitFactory(entity=other, name="Secrétariat")

    chief = holder(PositionFactory(unit=sg, title="Secrétaire général"), *P.ALL)
    head_pos = PositionFactory(unit=tech, title="Chef du service technique")
    head = holder(head_pos, P.VIEW, P.ASSIGN, P.CHANGE, scope=Grant.Scope.UNIT)
    Grant.objects.create(position=head_pos, permission=P.ADD)
    agent = holder(PositionFactory(unit=tech, title="Technicien"), P.ADD)  # no view right: only own tasks
    outsider = holder(PositionFactory(unit=other_unit, title="Agent Yaoundé"), *P.ALL)

    def make(title="Préparer le rapport", actor=None, **kw):
        return svc.create_task(actor=actor or chief, entity_id=kw.pop("entity_id", hall.id), title=title, **kw)

    return SimpleNamespace(hall=hall, other=other, sg=sg, tech=tech, other_unit=other_unit, chief=chief,
                           head=head, agent=agent, outsider=outsider, make=make)


def api_as(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client
