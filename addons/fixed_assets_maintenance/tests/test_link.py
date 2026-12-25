"""Add-on fixed_assets_maintenance: asset ↔ equipment, scrap on disposal."""

import datetime as dt

import pytest

from addons.fixed_assets_maintenance import services as s
from modules.fixed_assets import services as fa
from modules.fixed_assets.tests.conftest import f  # noqa: F401
from modules.maintenance import defaults as mdefaults
from modules.maintenance import permissions as MP
from modules.maintenance.services import assets as massets
from modules.maintenance.services.work import cancel_work_order, create_work_order
from omni.core.models import Assignment, Grant

pytestmark = pytest.mark.django_db


def test_link_and_dispose(f):  # noqa: F811
    mdefaults.install(f.entity)
    pos = Assignment.objects.filter(user=f.boss).first().position
    for p in MP.ALL:
        Grant.objects.get_or_create(position=pos, permission=p)
    massets.create_site(actor=f.boss, entity_id=f.entity.pk, code="siege", name="Siège", unit_id=pos.unit_id)
    a = fa.save_asset(
        actor=f.boss,
        entity_id=f.entity.pk,
        name="Groupe électrogène",
        category=f.office,
        acquisition_date=dt.date(2026, 1, 1),
        cost="5000000",
        years=5,
        method="linear",
    )
    lk = s.link(actor=f.boss, asset=a)
    assert lk.equipment.name == "Groupe électrogène" and s.link(actor=f.boss, asset=a).pk == lk.pk
    wo = create_work_order(actor=f.boss, entity_id=f.entity.pk, title="Vidange", equipment_id=lk.equipment_id)
    assert s.summary(lk)["work_orders_count"] == 1
    cancel_work_order(actor=f.boss, work_order=wo, reason="Test")
    s.on_disposed("fixed_assets.disposed", {"asset_id": str(a.pk), "entity_id": f.entity.pk})
    lk.equipment.refresh_from_db()
    assert lk.equipment.status == "scrapped"
