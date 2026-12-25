"""A distributor: a fleet manager, a dispatcher, two drivers, management, an outsider; a van in order."""
from __future__ import annotations

import datetime as dt
from types import SimpleNamespace

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from modules.fleet import defaults
from modules.fleet import permissions as P
from modules.fleet.models import DocumentType, VehicleType
from modules.fleet.services import deliveries as dlv
from modules.fleet.services import vehicles as veh
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder

TODAY = timezone.localdate()


@pytest.fixture
def co(db):
    ent = EntityFactory(name="Distribution du Wouri", code="DDW")
    other = EntityFactory(name="Autre", code="AUT")
    logistics = UnitFactory(entity=ent, name="Logistique")
    defaults.install(ent)
    defaults.install(other)
    manager = holder(PositionFactory(unit=logistics, title="Responsable flotte"), P.MANAGE, P.DISPATCH, P.REPORT)
    dispatcher = holder(PositionFactory(unit=logistics, title="Répartiteur"), P.DISPATCH, P.VIEW)
    alice = holder(PositionFactory(unit=logistics, title="Chauffeur"), P.DRIVE)
    bruno = holder(PositionFactory(unit=logistics, title="Chauffeur PL"), P.DRIVE)
    management = holder(PositionFactory(unit=logistics, title="DG"), P.VIEW, P.REPORT)
    outsider = holder(PositionFactory(unit=UnitFactory(entity=other, name="X")), *P.ALL)
    types = {t.code: t for t in VehicleType.objects.filter(entity=ent)}
    docs = {t.code: t for t in DocumentType.objects.filter(entity=ent)}

    def vehicle(plate="LT 123 AB", type_code="van", odometer=10000, papers=True, **kw):
        v = veh.create_vehicle(actor=manager, entity_id=ent.id, plate=plate, type_id=types[type_code].id,
                               odometer=odometer, **kw)
        if papers:
            for code in ("insurance", "inspection", "registration", "road_tax"):
                veh.add_document(actor=manager, vehicle=v, type_id=docs[code].id, issued_on=TODAY - dt.timedelta(30),
                                 expires_on=TODAY + dt.timedelta(days=200))
        return v

    def driver(user, categories="B", expires=TODAY + dt.timedelta(days=400)):
        return veh.save_driver(actor=manager, entity_id=ent.id, user_id=user.pk, licence_number="CM-123",
                               licence_categories=categories, licence_expires_on=expires)

    def delivery(name="Boutique Ndoumbè", weight=100, on=TODAY, **kw):
        return dlv.create_delivery(actor=dispatcher, entity_id=ent.id, planned_on=on, recipient_name=name,
                                   address="Rue Joss, Douala", recipient_phone="699000000", weight_kg=weight, **kw)

    return SimpleNamespace(ent=ent, other=other, unit=logistics, manager=manager, dispatcher=dispatcher, alice=alice,
                           bruno=bruno, management=management, outsider=outsider, types=types, docs=docs,
                           vehicle=vehicle, driver=driver, delivery=delivery)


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
