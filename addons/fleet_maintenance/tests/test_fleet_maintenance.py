"""Add-on fleet_maintenance: RG01–RG03."""

import datetime as dt
from decimal import Decimal

import pytest

from addons.fleet_maintenance import services as s
from addons.fleet_maintenance.models import Job
from modules.fleet.models import Expense
from modules.fleet.services import vehicles as veh
from modules.fleet.tests.conftest import co  # noqa: F401 — fixture reused
from modules.maintenance import defaults as mdefaults
from modules.maintenance.models import PartUsage, SparePart

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(co):  # noqa: F811
    mdefaults.install(co.ent)
    co.v = co.vehicle(odometer=48000)
    co.svc = veh.save_service(
        actor=co.manager,
        vehicle=co.v,
        label="Vidange",
        interval_km=10000,
        last_done_km=38500,
        last_done_on=dt.date(2026, 6, 1),
    )
    return co


def test_rg01_one_order_per_due_service(w):
    s.on_due("fleet.service_due", {"id": str(w.svc.pk), "entity_id": w.ent.pk})
    s.on_due("fleet.service_due", {"id": str(w.svc.pk), "entity_id": w.ent.pk})
    job = Job.objects.get()
    assert job.work_order.kind == "preventive" and job.work_order.title == "LT 123 AB · Vidange"
    assert "48000 km" in job.work_order.description


def test_rg02_rg03_validation_marks_service_done(w):
    job = s.order_for(w.svc)
    part = SparePart.objects.create(entity_id=w.ent.pk, code="HUILE", name="Huile 5L", unit_cost=Decimal("12000"))
    PartUsage.objects.create(
        entity_id=w.ent.pk, work_order=job.work_order, part=part, quantity=2, unit_cost=Decimal("12000")
    )
    s.on_validated("maintenance.work_order_validated", {"work_order_id": str(job.work_order_id)})
    job.refresh_from_db()
    w.svc.refresh_from_db()
    assert job.state == "done" and job.error == "" and w.svc.next_due_km == 58000
    assert Expense.objects.get(vehicle=w.v).amount == Decimal("24000")
    job2 = s.order_for(w.svc)
    s.on_cancelled("x", {"work_order_id": str(job2.work_order_id)})
    assert Job.objects.get(pk=job2.pk).state == "cancelled"
