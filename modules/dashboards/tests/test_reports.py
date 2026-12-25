"""F11 — dashboard PDF and scheduled sending; F04 reordering by drag and drop."""
from __future__ import annotations

import datetime as dt

import pytest
from django.core.exceptions import ValidationError

from modules.dashboards.services import boards
from modules.dashboards.services.reports import dashboard_pdf, send_scheduled, set_schedule
from omni.core.permissions import PermissionDenied

from .conftest import api_as

MONDAY = dt.date(2026, 12, 21)


def _board(org):
    d = boards.create_dashboard(actor=org.manager, entity_id=org.ent.id, name="Pilotage")
    a = boards.add_widget(actor=org.manager, dashboard=d, indicator="test.sales")
    b = boards.add_widget(actor=org.manager, dashboard=d, indicator="test.sales", shape="kpi")
    return d, a, b


def test_pdf_and_schedule(org, mailoutbox):
    d, _a, _b = _board(org)
    assert dashboard_pdf(d, org.manager)[:4] == b"%PDF"
    with pytest.raises(ValidationError):
        set_schedule(actor=org.manager, dashboard=d, frequency="weekly", recipients="")
    with pytest.raises(ValidationError):
        set_schedule(actor=org.manager, dashboard=d, frequency="weekly", recipients="pas-une-adresse")
    with pytest.raises(PermissionDenied):
        set_schedule(actor=org.employee, dashboard=d, frequency="weekly", recipients="dg@minfi.cm")
    set_schedule(actor=org.manager, dashboard=d, frequency="weekly", recipients="dg@minfi.cm; daf@minfi.cm")
    assert send_scheduled(MONDAY + dt.timedelta(days=1)) == 0            # Tuesday: nothing
    assert send_scheduled(MONDAY) == 1
    assert mailoutbox[0].to == ["dg@minfi.cm", "daf@minfi.cm"] and mailoutbox[0].attachments[0][2] == "application/pdf"
    assert send_scheduled(MONDAY) == 0                                    # once a day at most


def test_api_reorder_pdf_schedule(org):
    d, a, b = _board(org)
    api = api_as(org.manager)
    assert api.post(f"/api/v1/dashboards/boards/{d.pk}/reorder", {"ids": [str(b.pk), str(a.pk)]},
                    format="json").status_code == 204
    assert [w.pk for w in d.widgets.all()] == [b.pk, a.pk]
    r = api.get(f"/api/v1/dashboards/boards/{d.pk}/pdf")
    assert r.status_code == 200 and r["Content-Type"] == "application/pdf"
    r = api.post(f"/api/v1/dashboards/boards/{d.pk}/schedule", {"report_frequency": "monthly",
                                                                "report_recipients": "dg@minfi.cm"}, format="json")
    assert r.status_code == 200 and r.json()["report_frequency"] == "monthly"
