"""Add-on projects_timesheet_billing: RG01–RG05."""

import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from addons.projects_timesheet_billing import services as s
from modules.projects.services import project as svc
from modules.projects.tests.conftest import office  # noqa: F401 — fixture reused
from omni.core.permissions import PermissionDenied
from omni.testing import contact
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(office):  # noqa: F811
    w = office
    w.p = w.make()
    svc.add_member(project=w.p, actor=w.chief, user_id=w.agent.pk)
    w.client_ = contact(w.hall, "Communauté urbaine de Douala", kind="organization")
    w.today = timezone.localdate()
    return w


def test_rg01_rg02_rg03_record(w):
    e = s.record(actor=w.agent, project=w.p, hours="3,5", note="Relevés")
    assert e.hours == Decimal("3.5") and e.rate == Decimal("15000")
    with pytest.raises(ValidationError):
        s.record(actor=w.agent, project=w.p, hours="9")  # 12.5 h > P02 12 h
    with pytest.raises(ValidationError):
        s.record(actor=w.agent, project=w.p, hours="1", date=w.today + dt.timedelta(days=1))
    with pytest.raises(PermissionDenied):
        s.record(actor=w.outsider, project=w.p, hours="1")
    with pytest.raises(PermissionDenied):
        s.record(actor=w.agent, project=w.p, hours="1", user=w.chief)
    s.configure(actor=w.chief, project=w.p, member_rates={w.agent.pk: "20000"})
    assert s.record(actor=w.agent, project=w.p, hours="2").rate == Decimal("20000")


def test_rg04_rg05_invoice(w):
    s.record(actor=w.agent, project=w.p, hours="4")
    s.record(actor=w.agent, project=w.p, hours="1", billable=False)
    s.record(actor=w.chief, project=w.p, hours="2", user=w.agent, date=w.today - dt.timedelta(days=1))
    with pytest.raises(ValidationError, match="client"):
        s.invoice(actor=w.chief, project=w.p)
    s.configure(actor=w.chief, project=w.p, customer=w.client_, hourly_rate="25000")
    with pytest.raises(PermissionDenied):
        s.invoice(actor=w.agent, project=w.p)
    doc = s.invoice(actor=w.chief, project=w.p)
    assert doc.customer == w.client_ and doc.lines.get().quantity == Decimal("6")
    assert doc.untaxed == Decimal("90000")  # rate frozen at entry: 6 h × 15 000
    with pytest.raises(ValidationError):
        s.invoice(actor=w.chief, project=w.p)
    e = w.p.time_entries.exclude(invoice=None).first()
    with pytest.raises(ValidationError):
        s.delete(actor=w.agent, entry=e)


def test_api(w):
    api = client(w.agent)
    r = api.post(
        f"/api/v1/projects_timesheet_billing/projects/{w.p.pk}/entries", {"hours": "2", "note": "Plans"}, format="json"
    )
    assert r.status_code == 200 and r.json()["entries"][0]["hours"] == "2.00" and r.json()["entries"][0]["rate"] is None
    assert (
        api.post(f"/api/v1/projects_timesheet_billing/projects/{w.p.pk}/invoice", {}, format="json").status_code == 403
    )
    r = client(w.chief).post(
        f"/api/v1/projects_timesheet_billing/projects/{w.p.pk}/settings", {"customer": w.client_.pk}, format="json"
    )
    assert r.status_code == 200 and r.json()["customer"]["name"]
    assert client(w.outsider).get(f"/api/v1/projects_timesheet_billing/projects/{w.p.pk}").status_code == 404
