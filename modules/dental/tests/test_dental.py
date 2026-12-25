"""Module 51: FDI numbering, quote acceptance, care, chart update, billing, recall, isolation."""
import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from modules.dental import services as s
from modules.dental.models import DentalPatient, ToothRecord, TreatmentItem, TreatmentPlan
from modules.dental.workflows import plan_flow
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("dental")
    w.pat = DentalPatient.objects.create(entity=w.a, contact=contact(w.a, "Alice Tchoua", kind="person"))
    w.plan = TreatmentPlan.objects.create(entity=w.a, number="DEV-T-1", patient=w.pat, date=timezone.localdate())
    return w


def item(w, **kw):
    i = TreatmentItem(entity=w.a, plan=TreatmentPlan.objects.get(pk=w.plan.pk), **kw)
    s.validate_item(i)
    i.save()
    return i


def test_contract(w):
    assert_contract("dental")
    assert_defaults_idempotent("dental", w.a)


def test_rg01_fdi():
    assert s.valid_fdi(11) and s.valid_fdi(48) and s.valid_fdi(85)
    assert not s.valid_fdi(19) and not s.valid_fdi(86) and not s.valid_fdi(50)


def test_cycle_rg02_to_rg06(w):
    a = item(w, tooth=36, surface="O", procedure="Composite", price=Decimal("25000"), result_state="filled")
    item(w, procedure="Détartrage", price=Decimal("15000"))
    with pytest.raises(Exception, match="RG03"):
        a.done_on = timezone.localdate()
        s.validate_item(a)
    plan = plan_flow.run(w.plan, "accept", actor=w.manager)
    assert plan.total == Decimal("40000")
    with pytest.raises(Exception, match="RG02"):
        item(w, procedure="Extra", price=Decimal("1"))
    with pytest.raises(Exception, match="RG04"):
        plan_flow.run(plan, "finish", actor=w.manager)
    TreatmentItem.objects.filter(plan=plan).update(done_on=dt.date(2026, 12, 1))
    plan = plan_flow.run(plan, "finish", actor=w.manager)
    assert plan.invoice.state == "posted"
    assert ToothRecord.objects.get(patient=w.pat, tooth=36).state == "filled"
    assert DentalPatient.objects.get(pk=w.pat.pk).next_recall == dt.date(2027, 6, 1)    # P02 6 months


def test_api_isolation(w):
    assert w.api_nobody.get("/api/v1/dental/patients").json()["total"] == 0
    assert w.api_b.get(f"/api/v1/dental/patients/{w.pat.pk}").status_code == 404
    r = w.api.post("/api/v1/dental/teeth", {"entity_id": w.a.pk, "patient_id": w.pat.pk, "tooth": 99,
                                             "state": "caries"}, format="json")
    assert r.status_code == 422
