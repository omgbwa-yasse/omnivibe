"""SD01 configuration screens (categories, asset types, SLA), asset import (module 123), AI tools (module 8)."""
from __future__ import annotations

import pytest
from django.core.exceptions import ValidationError

from modules.ai_assistant.module_tools.helpdesk import helpdesk_find_asset, helpdesk_open_tickets
from modules.helpdesk.importer import create_row
from modules.helpdesk.models import Asset, SlaRule, TicketCategory
from modules.helpdesk.services import config
from omni.core.permissions import PermissionDenied

from .conftest import api_as


def test_add_and_archive_category_admin_only(office):
    c = config.add_reference(actor=office.manager, entity_id=office.ent.id, kind="categories", code="Téléphonie",
                             label="Téléphonie", team_id=office.it.id)
    assert c.code == "telephonie" and c.team_id == office.it.id
    with pytest.raises(ValidationError):                                    # same code twice
        config.add_reference(actor=office.manager, entity_id=office.ent.id, kind="categories", code="telephonie",
                             label="x")
    with pytest.raises(PermissionDenied):
        config.add_reference(actor=office.keeper, entity_id=office.ent.id, kind="categories", code="z", label="z")
    assert config.toggle_reference(actor=office.manager, kind="categories", obj_id=c.pk).is_active is False


def test_sla_upsert_and_rules(office):
    r = config.save_sla(actor=office.manager, entity_id=office.ent.id, category_id=office.hardware.id,
                        priority="high", response_hours=2, resolution_hours=8)
    r2 = config.save_sla(actor=office.manager, entity_id=office.ent.id, category_id=office.hardware.id,
                         priority="high", response_hours=1, resolution_hours=4)
    assert r.pk == r2.pk and SlaRule.objects.get(pk=r.pk).resolution_hours == 4
    with pytest.raises(ValidationError):
        config.save_sla(actor=office.manager, entity_id=office.ent.id, category_id=None, priority="high",
                        response_hours=8, resolution_hours=2)


def test_config_api(office):
    api = api_as(office.manager)
    r = api.post("/api/v1/helpdesk/config/asset-types", {"entity_id": office.ent.id, "code": "tablet",
                                                          "label": "Tablette", "prefix": "tab"}, format="json")
    assert r.status_code == 201
    r = api.post("/api/v1/helpdesk/config/sla", {"entity_id": office.ent.id, "priority": "low",
                                                 "response_hours": 8, "resolution_hours": 40}, format="json")
    assert r.status_code == 201
    assert api.delete(f"/api/v1/helpdesk/config/sla/{r.json()['id']}").status_code == 204
    cat = TicketCategory.objects.filter(entity=office.ent).first()
    r = api.post(f"/api/v1/helpdesk/config/categories/{cat.pk}/team", {"team_id": office.hr.id}, format="json")
    assert r.status_code == 200
    assert api_as(office.alice).post("/api/v1/helpdesk/config/sla", {
        "entity_id": office.ent.id, "priority": "low", "response_hours": 8, "resolution_hours": 40},
        format="json").status_code == 403


def test_import_asset_and_ai_tools(office):
    label = create_row(actor=office.keeper, entity_id=office.ent.id, context={},
                       row={"name": "Portable compta", "type": "laptop", "serial_number": "SN-1",
                            "purchase_date": "10/01/2026", "purchase_cost": "450 000"})
    a = Asset.objects.get(entity=office.ent, serial_number="SN-1")
    assert label.startswith(a.tag) and a.purchase_cost == 450000
    with pytest.raises(ValidationError):
        create_row(actor=office.keeper, entity_id=office.ent.id, context={}, row={"name": "X", "type": "?"})
    office.ticket()
    assert len(helpdesk_open_tickets(user=office.manager, entity_id=office.ent.id)["tickets"]) == 1
    assert helpdesk_open_tickets(user=office.outsider, entity_id=office.ent.id)["tickets"] == []
    assert helpdesk_find_asset(user=office.keeper, entity_id=office.ent.id, query="SN-1")["assets"]
