"""A town hall with two units: an SG who manages projects and budget, a unit head, an agent."""
from __future__ import annotations

import datetime as dt
from types import SimpleNamespace

import pytest
from rest_framework.test import APIClient

from modules.projects import permissions as P
from modules.projects.services import project as svc
from modules.tasks import permissions as T
from omni.core.models import Grant
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder

START = dt.date(2026, 1, 5)
END = dt.date(2026, 6, 30)


@pytest.fixture
def office(db):
    hall = EntityFactory(name="Mairie de Douala 1er")
    other = EntityFactory(name="Mairie de Yaoundé 2e")
    sg = UnitFactory(entity=hall, name="Secrétariat général")
    tech = UnitFactory(entity=hall, name="Service technique")
    other_unit = UnitFactory(entity=other, name="Secrétariat")

    chief = holder(PositionFactory(unit=sg, title="Secrétaire général"), *P.ALL, *T.ALL)
    head_pos = PositionFactory(unit=tech, title="Chef du service technique")
    head = holder(head_pos, P.VIEW, P.CHANGE, T.VIEW, scope=Grant.Scope.UNIT)
    Grant.objects.create(position=head_pos, permission=P.VIEW_BUDGET, scope=Grant.Scope.UNIT)
    agent = holder(PositionFactory(unit=tech, title="Technicien"), P.VIEW)
    outsider = holder(PositionFactory(unit=other_unit, title="Agent Yaoundé"), *P.ALL, *T.ALL)

    def make(actor=None, **kw):
        defaults = dict(entity_id=hall.id, name="Construction du marché central", start_date=START, end_date=END)
        defaults.update(kw)
        return svc.create_project(actor=actor or chief, **defaults)

    return SimpleNamespace(hall=hall, other=other, sg=sg, tech=tech, other_unit=other_unit, chief=chief,
                           head=head, agent=agent, outsider=outsider, make=make)


def api_as(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client
