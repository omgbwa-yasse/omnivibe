"""A factory with two workshops: a manager, a team leader, a technician, an employee, an outsider."""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from rest_framework.test import APIClient

from modules.maintenance import defaults
from modules.maintenance import permissions as P
from modules.maintenance.models import EquipmentType
from modules.maintenance.services import assets, work
from omni.core.models import Grant
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder


@pytest.fixture
def plant(db):
    ent = EntityFactory(name="Brasserie de Douala", code="BDL")
    other = EntityFactory(name="Usine de Garoua", code="GAR")
    tech_unit = UnitFactory(entity=ent, name="Maintenance")
    prod = UnitFactory(entity=ent, name="Production")
    other_unit = UnitFactory(entity=other, name="Maintenance Garoua")
    defaults.install(ent)
    defaults.install(other)

    manager = holder(PositionFactory(unit=tech_unit, title="Responsable maintenance"), *P.ALL)
    leader = holder(PositionFactory(unit=tech_unit, title="Chef d'équipe"), P.VIEW, P.REQUEST, P.TRIAGE, P.PLAN,
                    P.EXECUTE, P.REPORT)
    technician = holder(PositionFactory(unit=tech_unit, title="Technicien"), P.VIEW, P.REQUEST,
                        scope=Grant.Scope.UNIT)
    employee = holder(PositionFactory(unit=prod, title="Opérateur"), P.REQUEST)
    outsider = holder(PositionFactory(unit=other_unit, title="Responsable Garoua"), *P.ALL)

    site = assets.create_site(actor=manager, entity_id=ent.id, code="usine", name="Usine principale",
                              unit_id=tech_unit.id)
    hall = assets.create_location(actor=manager, site=site, code="hall-a", name="Hall A")
    machine = EquipmentType.objects.get(entity=ent, code="machine")
    pump = assets.create_equipment(actor=manager, entity_id=ent.id, name="Pompe de brassage", type_id=machine.id,
                                   site_id=site.id, location_id=hall.id)

    def wo(**kw):
        kw.setdefault("title", "Fuite sur la pompe")
        kw.setdefault("equipment_id", pump.id)
        return work.create_work_order(actor=kw.pop("actor", manager), entity_id=kw.pop("entity_id", ent.id), **kw)

    return SimpleNamespace(ent=ent, other=other, tech_unit=tech_unit, prod=prod, manager=manager, leader=leader,
                           technician=technician, employee=employee, outsider=outsider, site=site, hall=hall,
                           machine=machine, pump=pump, wo=wo)


def api_as(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client
