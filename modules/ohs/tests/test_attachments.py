"""F16 attachments (RG20, RG21) and the PDF risk register (R01)."""
from __future__ import annotations

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile

from modules.attendance.tests.conftest import api_as
from modules.ohs.models import Attachment, HazardCategory
from modules.ohs.services import attachments as att
from modules.ohs.services import incidents as inc
from modules.ohs.services import risks
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied

from .test_ohs import _report

pytestmark = pytest.mark.django_db


def _file(name="photo.jpg", content=b"\xff\xd8\xff fake jpeg"):
    return SimpleUploadedFile(name, content, content_type="image/jpeg")


def test_f16_reporter_attaches_photo_then_locked(ohs):
    i = _report(ohs, kind="near_miss")
    x = att.add(actor=ohs.alice_user, target=i, upload=_file())
    assert x.incident_id == i.pk and att.can_read(ohs.alice_user, x)
    with pytest.raises(PermissionDenied):                      # bob is not the reporter
        att.add(actor=ohs.bob_user, target=i, upload=_file())
    inc.start_investigation(actor=ohs.hse, incident=i)
    i.refresh_from_db()
    with pytest.raises(PermissionDenied):                      # RG21: reporter only while reported
        att.add(actor=ohs.alice_user, target=i, upload=_file())
    with pytest.raises(ValidationError):                       # type checked
        att.add(actor=ohs.hse, target=i, upload=_file("virus.exe"))
    inc.close_incident(actor=ohs.hse, incident=i)
    i.refresh_from_db()
    with pytest.raises(InvalidTransition):                     # evidence of a closed incident stays
        att.remove(actor=ohs.hse, attachment=x)


def test_rg20_medical_file_hidden(ohs):
    i = _report(ohs)
    with pytest.raises(PermissionDenied):                      # cannot file what one cannot read
        att.add(actor=ohs.alice_user, target=i, upload=_file("arret.pdf"), medical=True)
    x = att.add(actor=ohs.hse, target=i, upload=_file("arret.pdf"), title="Certificat d'arrêt", medical=True)
    r = api_as(ohs.hse).get(f"/api/v1/ohs/attachments/{x.pk}")
    assert r.status_code == 200
    assert api_as(ohs.chief).get(f"/api/v1/ohs/attachments/{x.pk}").status_code == 403
    detail = api_as(ohs.chief).get(f"/api/v1/ohs/incidents/{i.pk}").json()
    assert detail["attachments"] == []
    assert len(api_as(ohs.hse).get(f"/api/v1/ohs/incidents/{i.pk}").json()["attachments"]) == 1


def test_api_upload_and_pdf(ohs):
    cat = HazardCategory.objects.get(entity=ohs.hq, code="PHYS")
    h = risks.save_hazard(actor=ohs.hse, entity_id=ohs.hq.pk, data={
        "site": ohs.site, "zone": ohs.zone, "category": cat, "activity": "Presse", "severity": 4, "probability": 3,
        "description": "Écrasement des mains " * 12, "existing_measures": "Carter"})
    r = api_as(ohs.hse).post(f"/api/v1/ohs/hazards/{h.pk}/attachments", {"file": _file(), "title": "Presse 2"},
                             format="multipart")
    assert r.status_code == 201, r.content
    rows = api_as(ohs.chief).get(f"/api/v1/ohs/hazards?entity={ohs.hq.pk}").json()
    assert rows[0]["attachments"][0]["title"] == "Presse 2"
    pdf = api_as(ohs.chief).get(f"/api/v1/ohs/hazards/pdf?entity={ohs.hq.pk}")
    assert pdf.status_code == 200 and pdf["Content-Type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF") and b"Document unique" in pdf.content
    assert api_as(ohs.outsider).get(f"/api/v1/ohs/hazards/pdf?entity={ohs.hq.pk}").status_code in (403, 404)
    r = api_as(ohs.hse).delete(f"/api/v1/ohs/attachments/{Attachment.objects.get().pk}")
    assert r.status_code == 204 and not Attachment.objects.exists()
