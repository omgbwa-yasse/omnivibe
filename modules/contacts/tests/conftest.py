"""Two entities, the postes of docs/01-cadrage.md (decision 3), and a small address book."""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from rest_framework.test import APIClient

from modules.contacts import permissions as P
from modules.contacts.services import contact as svc
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder


@pytest.fixture
def book(db):
    hall = EntityFactory(name="Mairie de Douala 1er")
    other = EntityFactory(name="Mairie de Yaoundé 2e")
    sg_unit = UnitFactory(entity=hall, name="Secrétariat général")
    other_unit = UnitFactory(entity=other, name="Secrétariat")

    agent = holder(PositionFactory(unit=sg_unit, title="Agent du courrier"), P.VIEW, P.ADD, P.CHANGE, P.VIEW_PERSONAL)
    admin = holder(PositionFactory(unit=sg_unit, title="Secrétaire général"), *P.ALL)
    reader = holder(PositionFactory(unit=sg_unit, title="Maire"), P.VIEW)
    outsider = holder(PositionFactory(unit=other_unit, title="Agent Yaoundé"), *P.ALL)

    def make(name, kind="person", actor=None, entity=None, **kw):
        return svc.create_contact(actor=actor or admin, entity_id=(entity or hall).id, kind=kind, name=name,
                                  allow_duplicate=kw.pop("allow_duplicate", False), **kw)

    ministry = make("Ministère des Finances", "company", email="contact@minfi.example.cm", phone="+237 222 23 00 00")
    marie = make("Marie Ngo Bassa", email="marie@example.cm", phone="+237 677 45 12 90", address="Akwa",
                 notes="Demande d'acte en cours")
    return SimpleNamespace(hall=hall, other=other, agent=agent, admin=admin, reader=reader, outsider=outsider,
                           ministry=ministry, marie=marie, make=make)


def api_as(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client
