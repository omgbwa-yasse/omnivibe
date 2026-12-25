"""Add-on ohs_maintenance: a hazard on an equipment becomes a work order."""

import pytest
from django.core.exceptions import ValidationError

from addons.ohs_maintenance import services as s
from modules.maintenance import defaults as mdefaults
from modules.maintenance import permissions as MP
from modules.maintenance.models import EquipmentType, WorkOrder
from modules.maintenance.services import assets as massets
from modules.ohs.models import HazardCategory
from modules.ohs.services import risks
from modules.ohs.tests.conftest import api_as, company, events, ohs  # noqa: F401
from omni.core.models import Assignment, Grant

pytestmark = pytest.mark.django_db


def test_hazard_work_order(ohs):  # noqa: F811
    mdefaults.install(ohs.hq)
    pos = Assignment.objects.filter(user=ohs.hse).first().position
    for p in MP.ALL:
        Grant.objects.get_or_create(position=pos, permission=p)
    site = massets.create_site(actor=ohs.hse, entity_id=ohs.hq.pk, code="usine", name="Usine", unit_id=pos.unit_id)
    eq = massets.create_equipment(
        actor=ohs.hse,
        entity_id=ohs.hq.pk,
        name="Presse 2",
        type_id=EquipmentType.objects.filter(entity=ohs.hq).first().pk,
        site_id=site.pk,
    )
    cat = HazardCategory.objects.get(entity=ohs.hq, code="PHYS")
    h = risks.save_hazard(
        actor=ohs.hse,
        entity_id=ohs.hq.pk,
        data={
            "site": ohs.site,
            "zone": ohs.zone,
            "category": cat,
            "activity": "Presse 2",
            "description": "Écrasement des mains",
            "severity": 4,
            "probability": 3,
        },
    )
    with pytest.raises(ValidationError):
        s.order_for_hazard(actor=ohs.hse, hazard=h)
    out = s.order_for_hazard(actor=ohs.hse, hazard=h, equipment_id=eq.pk)
    wo = WorkOrder.objects.get(pk=out["id"])
    assert wo.equipment_id == eq.pk and wo.priority == "high" and "Écrasement" in wo.description
    assert s.rows(ohs.hq.pk)[0]["work_orders"] == 1
