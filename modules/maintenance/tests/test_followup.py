"""N04 and N05 daily reminders, printable work order, equipment import (module 123), AI tools (module 8)."""
from __future__ import annotations

import datetime as dt

import pytest
from django.core.exceptions import ValidationError

from modules.ai_assistant.module_tools.maintenance import maintenance_find_equipment, maintenance_open_work_orders
from modules.maintenance.importer import create_row
from modules.maintenance.models import Equipment, WorkOrder
from modules.maintenance.services import alerts, work
from omni.core.permissions import PermissionDenied
from omni.events import bus

from .conftest import api_as

TODAY = dt.date(2026, 12, 22)


def _capture(monkeypatch):
    seen = []
    real = bus.publish
    monkeypatch.setattr(bus, "publish", lambda e, p: (seen.append((e, p)), real(e, p)))
    return seen


def test_n04_overdue_first_day_then_weekly(plant, monkeypatch, django_capture_on_commit_callbacks):
    seen = _capture(monkeypatch)
    wo = plant.wo(due_on=TODAY - dt.timedelta(days=1))
    plant.wo(title="À jour", due_on=TODAY + dt.timedelta(days=3))
    with django_capture_on_commit_callbacks(execute=True):
        assert alerts.daily(TODAY, plant.ent.id)["overdue"] == 1
    ev = [p for e, p in seen if e == "maintenance.work_order_overdue"]
    assert ev[0]["number"] == wo.number and plant.manager.pk in ev[0]["recipient_ids"]
    assert alerts.daily(TODAY + dt.timedelta(days=1), plant.ent.id)["overdue"] == 0      # day 2: quiet
    assert alerts.daily(TODAY + dt.timedelta(days=6), plant.ent.id)["overdue"] == 1      # day 7: again
    WorkOrder.objects.filter(pk=wo.pk).update(status=WorkOrder.Status.DONE)
    assert alerts.daily(TODAY + dt.timedelta(days=13), plant.ent.id)["overdue"] == 0


def test_n05_warranty_30_days_before(plant):
    Equipment.objects.filter(pk=plant.pump.pk).update(warranty_until=TODAY + dt.timedelta(days=30))
    assert alerts.daily(TODAY, plant.ent.id)["warranty"] == 1
    assert alerts.daily(TODAY + dt.timedelta(days=1), plant.ent.id)["warranty"] == 0


def test_work_order_pdf_and_rights(plant):
    wo = plant.wo()
    assert work.work_order_pdf(wo=wo)[:4] == b"%PDF"
    r = api_as(plant.manager).get(f"/api/v1/maintenance/work-orders/{wo.pk}/pdf")
    assert r.status_code == 200 and r["Content-Type"] == "application/pdf"
    assert api_as(plant.outsider).get(f"/api/v1/maintenance/work-orders/{wo.pk}/pdf").status_code == 404


def test_import_equipment_row(plant):
    label = create_row(actor=plant.manager, entity_id=plant.ent.id, context={},
                       row={"name": "Compresseur", "type": "machine", "site": "usine", "criticality": "critique",
                            "warranty_until": "31/12/2027", "replacement_value": "1 500 000"})
    eq = Equipment.objects.get(entity=plant.ent, name="Compresseur")
    assert label.endswith("Compresseur") and eq.criticality == "A" and eq.warranty_until == dt.date(2027, 12, 31)
    with pytest.raises(ValidationError):
        create_row(actor=plant.manager, entity_id=plant.ent.id, context={},
                   row={"name": "X", "type": "inconnu", "site": "usine"})
    with pytest.raises(PermissionDenied):                                      # rights still apply
        create_row(actor=plant.employee, entity_id=plant.ent.id, context={},
                   row={"name": "Y", "type": "machine", "site": "usine"})


def test_ai_tools_respect_visibility(plant):
    plant.wo(due_on=TODAY - dt.timedelta(days=2))
    assert len(maintenance_open_work_orders(user=plant.manager, entity_id=plant.ent.id)["work_orders"]) == 1
    assert maintenance_open_work_orders(user=plant.outsider, entity_id=plant.ent.id)["work_orders"] == []
    assert maintenance_find_equipment(user=plant.manager, entity_id=plant.ent.id, query="pompe")["equipment"]
