"""Add-ons of module 118: documents, risk register, audit committee, auditors' time."""
from __future__ import annotations

import datetime as dt

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from modules.internal_audit.services import addons as svc
from modules.internal_audit.services import audits as audits_svc
from omni.core.permissions import PermissionDenied

from .conftest import api_as

TODAY = timezone.localdate()


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path


def test_documents_type_rights_and_api(co):
    a = co.audit()
    pdf = SimpleUploadedFile("preuve.pdf", b"%PDF-1.4 test", content_type="application/pdf")
    with pytest.raises(PermissionDenied):
        svc.add_document(actor=co.buyer, audit=a, upload=pdf)
    with pytest.raises(ValidationError):
        svc.add_document(actor=co.auditor, audit=a, upload=SimpleUploadedFile("x.exe", b"MZ"))
    doc = svc.add_document(actor=co.auditor, audit=a, upload=pdf, title="Bon de commande 42")
    api = api_as(co.auditor)
    assert api.get(f"/api/v1/internal-audit/audits/{a.pk}/documents").json()["data"][0]["title"] == "Bon de commande 42"
    r = api.get(f"/api/v1/internal-audit/documents/{doc.pk}")
    assert r.status_code == 200 and b"".join(r.streaming_content).startswith(b"%PDF")
    assert api_as(co.buyer).get(f"/api/v1/internal-audit/documents/{doc.pk}").status_code in (403, 404)
    assert api.delete(f"/api/v1/internal-audit/documents/{doc.pk}").status_code == 204


def test_risk_register_scale_residual_and_heat_map(co):
    base = {"code": "ach-01", "title": "Fractionnement des commandes", "likelihood": 4, "impact": 4,
            "residual_likelihood": 2, "residual_impact": 3, "area_id": co.area.id}
    with pytest.raises(PermissionDenied):
        svc.save_risk(actor=co.auditor, entity_id=co.ent.id, data=base)
    with pytest.raises(ValidationError):
        svc.save_risk(actor=co.cae, entity_id=co.ent.id, data={**base, "impact": 6})
    with pytest.raises(ValidationError):                                  # controls never add risk
        svc.save_risk(actor=co.cae, entity_id=co.ent.id, data={**base, "residual_likelihood": 5,
                                                                "residual_impact": 5})
    r = svc.save_risk(actor=co.cae, entity_id=co.ent.id, data=base)
    assert r.code == "ACH-01" and r.score == 16 and r.residual_score == 6
    with pytest.raises(ValidationError):
        svc.save_risk(actor=co.cae, entity_id=co.ent.id, data=base)      # code taken
    assert svc.heat_map(co.ent.id)[5 - 3][2 - 1] == 1
    body = api_as(co.committee).get(f"/api/v1/internal-audit/risks?entity={co.ent.id}").json()
    assert body["data"][0]["code"] == "ACH-01"


def test_committee_meeting_minutes_locked(co):
    a = co.audit()
    with pytest.raises(PermissionDenied):
        svc.save_meeting(actor=co.committee, entity_id=co.ent.id, data={"title": "Comité", "date": str(TODAY)})
    m = svc.save_meeting(actor=co.cae, entity_id=co.ent.id,
                         data={"title": "Comité T4", "date": str(TODAY + dt.timedelta(days=3)), "audit_ids": [a.pk]})
    with pytest.raises(ValidationError):
        svc.hold_meeting(actor=co.cae, meeting=m, minutes="…")         # not yet
    m = svc.save_meeting(actor=co.cae, entity_id=co.ent.id, data={"date": str(TODAY)}, meeting=m)
    with pytest.raises(ValidationError):
        svc.hold_meeting(actor=co.cae, meeting=m, minutes="")
    svc.hold_meeting(actor=co.cae, meeting=m, minutes="Rapport achats présenté", decisions="Suivi trimestriel")
    with pytest.raises(ValidationError):
        svc.save_meeting(actor=co.cae, entity_id=co.ent.id, data={"title": "Changé"}, meeting=m)
    rows = api_as(co.committee).get(f"/api/v1/internal-audit/committee?entity={co.ent.id}").json()["data"]
    assert rows[0]["status"] == "held" and rows[0]["audits"][0]["number"] == a.number


def test_time_rules_and_budget(co):
    a = co.audit()
    audits_svc.start_audit(actor=co.auditor, audit=a)
    with pytest.raises(ValidationError):
        svc.log_time(actor=co.auditor, audit=a, date=TODAY + dt.timedelta(days=1), hours=2)
    with pytest.raises(ValidationError):
        svc.log_time(actor=co.auditor, audit=a, date=TODAY, hours=25)
    with pytest.raises(PermissionDenied):
        svc.log_time(actor=co.buyer, audit=a, date=TODAY, hours=2)
    svc.log_time(actor=co.auditor, audit=a, date=TODAY, hours=20)
    with pytest.raises(ValidationError):
        svc.log_time(actor=co.auditor, audit=a, date=TODAY, hours=5)     # 25 h in one day
    with pytest.raises(PermissionDenied):
        svc.set_budget(actor=co.buyer_auditor, audit=a, hours=40)
    svc.set_budget(actor=co.auditor, audit=a, hours=40)
    a.refresh_from_db()
    summary = svc.time_summary(a)
    assert summary["spent"] == 20 and summary["used_rate"] == 50
    r = api_as(co.auditor).post(f"/api/v1/internal-audit/audits/{a.pk}/time",
                                {"date": str(TODAY - dt.timedelta(days=1)), "hours": "3.5", "activity": "planning"},
                                format="json")
    assert r.status_code == 200 and str(r.json()["summary"]["spent"]) in ("23.50", "23.5")
