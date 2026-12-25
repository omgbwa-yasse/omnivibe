"""A town hall with two units and the four postes of docs/04-activites.md, plus an outsider."""
from __future__ import annotations

import datetime as dt
from types import SimpleNamespace

import pytest
from rest_framework.test import APIClient

from modules.correspondence import permissions as P
from modules.correspondence.services import mail as svc
from omni.core.models import Grant
from omni.testing import EntityFactory, PositionFactory, UnitFactory, contact, holder

TODAY = dt.date(2026, 11, 20)


@pytest.fixture
def town(db):
    hall = EntityFactory(name="Mairie de Douala 1er")
    other = EntityFactory(name="Mairie de Yaoundé 2e")
    sg = UnitFactory(entity=hall, name="Secrétariat général")
    tech = UnitFactory(entity=hall, name="Service technique")
    finance = UnitFactory(entity=hall, name="Service financier")
    other_unit = UnitFactory(entity=other, name="Finances")

    clerk = holder(PositionFactory(unit=sg, title="Agent du courrier"), P.VIEW, P.ADD, P.CHANGE)
    chief = holder(PositionFactory(unit=sg, title="Secrétaire général"),
                   P.VIEW, P.ADD, P.CHANGE, P.ASSIGN, P.CLOSE, P.DISMISS, P.VIEW_CONFIDENTIAL)
    head_tech_pos = PositionFactory(unit=tech, title="Chef du service technique")
    head_tech = holder(head_tech_pos, P.VIEW, P.PROCESS, P.CLOSE, scope=Grant.Scope.UNIT)
    Grant.objects.create(position=head_tech_pos, permission=P.ADD)  # answers are registered entity-wide
    director_pos = PositionFactory(unit=sg, title="Maire")
    director = holder(director_pos, P.VIEW, P.VIEW_CONFIDENTIAL, P.ASSIGN)
    Grant.objects.create(position=director_pos, permission=P.ASSIGN, deny=True)  # sees all, assigns nothing
    outsider = holder(PositionFactory(unit=other_unit, title="Agent Yaoundé"), P.VIEW, P.ADD, P.ASSIGN)

    return SimpleNamespace(
        hall=hall, other=other, sg=sg, tech=tech, finance=finance, other_unit=other_unit,
        clerk=clerk, chief=chief, head_tech=head_tech, director=director, outsider=outsider,
        ministry=contact(hall, "Ministère de la Décentralisation"),
        citizen=contact(hall, "Marie Ngo Bassa", "person"),
        foreign=contact(other, "Contact Yaoundé"),
    )


@pytest.fixture
def register(town):
    """register(**overrides) → incoming mail registered by the clerk."""
    def _register(actor=None, **kw):
        data = {"entity_id": town.hall.id, "direction": "in", "correspondent_id": town.ministry.id,
                "subject": "Budget 2027", "date": TODAY, **kw}
        return svc.register_mail(actor=actor or town.clerk, **data)
    return _register


@pytest.fixture
def assigned(town, register):
    """An incoming mail assigned to the technical unit."""
    return svc.assign_mail(mail=register(), unit_id=town.tech.id, actor=town.chief)


def api_as(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client
