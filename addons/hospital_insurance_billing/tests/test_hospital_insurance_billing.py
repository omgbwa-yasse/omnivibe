"""Add-on hospital_insurance_billing: RG01–RG03."""

import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from addons.hospital_insurance_billing import services as s
from modules.hospital import defaults
from modules.hospital.models import Encounter, MedicalAct, Patient
from modules.hospital.workflows import encounter_flow
from modules.sales.models import SalesDocument
from omni.core.permissions import PermissionDenied
from omni.testing import contact
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("hospital", "sales")
    defaults.install(w.a)
    w.ins = contact(w.a, "Assurances Santé SA", kind="organization")
    for i, name in enumerate(("Awa Ngono", "Jean Mballa")):
        p = Patient.objects.create(
            entity=w.a,
            number=f"PAT-{i}",
            contact=contact(w.a, name, kind="person"),
            birth_date=dt.date(1990, 5, 1),
            sex="f",
            insurer=w.ins,
            coverage_percent=Decimal("80"),
            policy_number=f"POL-{i}",
        )
        e = Encounter.objects.create(
            entity=w.a,
            number=f"CS-{i}",
            patient=p,
            date=timezone.localdate(),
            reason="Fièvre",
            diagnosis="Paludisme",
            icd10="B54",
        )
        MedicalAct.objects.create(
            entity=w.a, encounter=e, kind="exam", description="TDR", date=e.date, unit_price=Decimal("5000")
        )
        e = encounter_flow.run(e, "close", actor=w.manager)
        encounter_flow.run(e, "bill", actor=w.manager)
    return w


def test_rg01_pending_and_claim(w):
    assert [r["count"] for r in s.pending_by_insurer(w.a.id)] == [2]
    c = s.create(actor=w.manager, entity_id=w.a.id, insurer_id=w.ins.id)
    assert c.lines.count() == 2 and c.total == Decimal("16000.00")  # 80 % of (5000 + 5000) × 2
    assert s.pending_by_insurer(w.a.id) == []
    with pytest.raises(ValidationError):
        s.create(actor=w.manager, entity_id=w.a.id, insurer_id=w.ins.id)
    with pytest.raises(PermissionDenied):
        s.create(actor=w.nobody, entity_id=w.a.id, insurer_id=w.ins.id)


def test_rg02_rg03_settle(w):
    c = s.create(actor=w.manager, entity_id=w.a.id, insurer_id=w.ins.id)
    with pytest.raises(ValidationError):
        s.settle(actor=w.manager, claim=c)
    s.submit(actor=w.manager, claim=c)
    a, b = c.lines.order_by("id")
    with pytest.raises(ValidationError, match="motif"):
        s.settle(actor=w.manager, claim=c, decisions={a.pk: {"accepted": "5000"}})
    c = s.settle(
        actor=w.manager,
        claim=c,
        decisions={a.pk: {"accepted": "5000", "reason": "Plafond de l'acte"}},
        reference="VIR-778",
    )
    assert c.state == "settled" and c.accepted == Decimal("13000.00")
    assert SalesDocument.objects.get(pk=b.invoice_id).state == "paid"
    assert SalesDocument.objects.get(pk=a.invoice_id).balance == Decimal("3000.00")
    assert s.rejections(w.a.id)[0]["reason"] == "Plafond de l'acte"


def test_api(w):
    r = w.api.post("/api/v1/hospital_insurance_billing/claims", {"entity": w.a.id, "insurer": w.ins.id}, format="json")
    assert r.status_code == 201
    pk = r.json()["id"]
    assert w.api.post(f"/api/v1/hospital_insurance_billing/claims/{pk}/submit", {}, format="json").status_code == 200
    line = r.json()["lines"][0]["id"]
    r = w.api.post(
        f"/api/v1/hospital_insurance_billing/claims/{pk}/settle",
        {f"accepted_{line}": "0", f"reason_{line}": "Hors garantie"},
        format="json",
    )
    assert r.status_code == 200 and r.json()["rejected"] == "8000.00"
    assert w.api.get(f"/api/v1/hospital_insurance_billing/claims/{pk}/export").status_code == 200
    assert w.api_b.get(f"/api/v1/hospital_insurance_billing/claims/{pk}").status_code == 404
    assert w.api_b.get(f"/api/v1/hospital_insurance_billing/claims?entity={w.a.id}").status_code == 403
