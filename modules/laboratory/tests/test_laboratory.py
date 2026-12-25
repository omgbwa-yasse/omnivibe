"""Module 40: catalogue, request cycle, flags, separation of duties, report, billing, isolation."""
from decimal import Decimal

import pytest
from django.utils import timezone

from modules.laboratory import defaults
from modules.laboratory import services as s
from modules.laboratory.models import LabRequest, LabResult, LabTest
from modules.laboratory.workflows import request_flow
from omni.core.errors import InvalidTransition
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("laboratory")
    defaults.install(w.a)
    w.patient = contact(w.a, "Paul Essomba", kind="person")
    w.req = LabRequest.objects.create(entity=w.a, number="LAB-T-1", patient=w.patient,
                                      requested_on=timezone.localdate(), prescriber="Dr Abena")
    w.glu = LabTest.objects.get(entity=w.a, code="glu")
    w.ge = LabTest.objects.get(entity=w.a, code="ge")
    return w


def add(w, test, by, value=None, text=""):
    r = LabResult(entity=w.a, request=w.req, test=test, value=value, text_value=text, created_by=by, updated_by=by)
    s.validate_result(r)
    r.save()
    return r


def test_contract_defaults(w):
    assert_contract("laboratory")
    assert_defaults_idempotent("laboratory", w.a)
    assert LabTest.objects.filter(entity=w.a).count() == 10


def test_rg04_flags(w):
    r = LabResult(entity=w.a, request=w.req, test=w.glu, value=Decimal("0.90"))
    assert s.flag_of(r) == "N"
    r.value = Decimal("1.30")
    assert s.flag_of(r) == "H"
    r.value = Decimal("0.30")
    assert s.flag_of(r) == "C"
    t = LabResult(entity=w.a, request=w.req, test=w.ge, text_value="Positif ++")
    assert s.flag_of(t) == "A"
    t.text_value = "négatif"
    assert s.flag_of(t) == "N"


def test_full_cycle_rg02_rg03_rg05_rg07(w):
    with pytest.raises(Exception, match="RG02"):
        request_flow.run(w.req, "collect", actor=w.manager)
    tech = w.nobody
    a = add(w, w.glu, tech)
    b = add(w, w.ge, tech)
    assert a.price == Decimal("2000.00") and a.unit == "g/L" and a.reference == "0.7 – 1.1"
    req = request_flow.run(w.req, "collect", actor=w.manager)
    assert req.due_at and req.total == Decimal("4000")
    with pytest.raises(Exception, match="RG03"):
        request_flow.run(req, "analysed", actor=w.manager)
    LabResult.objects.filter(pk=a.pk).update(value=Decimal("1.50"))
    LabResult.objects.filter(pk=b.pk).update(text_value="Négatif")
    req = request_flow.run(req, "analysed", actor=w.manager)
    with pytest.raises(Exception, match="RG09"):
        s.report(req)
    LabResult.objects.filter(pk=a.pk).update(updated_by=w.manager)        # the manager entered a result
    with pytest.raises(Exception, match="RG05"):
        request_flow.run(req, "validate", actor=w.manager)
    LabResult.objects.filter(pk=a.pk).update(updated_by=tech)
    req = request_flow.run(req, "validate", actor=w.manager)
    assert req.validated_by_id == w.manager.pk
    w.req = req
    with pytest.raises(Exception, match="RG06"):
        add(w, LabTest.objects.get(entity=w.a, code="crp"), tech, value=Decimal("3"))
    rep = s.report(req)
    assert {x["test"]: x["value"] for x in rep["results"]}["Glycémie à jeun"] == "1.5"
    req = request_flow.run(req, "deliver", actor=w.manager)
    assert req.invoice.customer_id == w.patient.pk and req.invoice.state == "posted"
    with pytest.raises(InvalidTransition):
        request_flow.run(req, "cancel", actor=w.manager, data={"reason": "x"})


def test_urgent_surcharge_and_turnaround(w, settings):
    from omni.core.settings import set_setting
    set_setting("laboratory", "urgent.surcharge_percent", "50", actor=w.manager, target_id=w.a.pk)
    LabRequest.objects.filter(pk=w.req.pk).update(priority="urgent")
    w.req.refresh_from_db()
    r = add(w, LabTest.objects.get(entity=w.a, code="ecbu"), w.nobody)
    assert r.price == Decimal("9000.00")
    req = request_flow.run(w.req, "collect", actor=w.manager)
    assert (req.due_at - req.collected_at).total_seconds() == 2 * 3600          # P05 instead of 72 h


def test_api_numbering_and_isolation(w):
    r = w.api.post("/api/v1/laboratory/requests", {"entity_id": w.a.pk, "patient_id": w.patient.pk,
                                                    "requested_on": "2026-12-22"}, format="json")
    assert r.status_code == 201 and r.json()["number"].startswith("LAB-2026-")
    assert w.api_nobody.get("/api/v1/laboratory/requests").json()["total"] == 0
    assert w.api_b.get(f"/api/v1/laboratory/requests/{w.req.pk}").status_code == 404
