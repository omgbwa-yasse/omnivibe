"""Add-on "Digital documents": attach files to a mail; inactive while archives are not configured."""
from __future__ import annotations
from modules.archives.testing import rule_for

import datetime as dt

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from modules.archives import permissions as AP
from modules.archives.services import archive as archives
from modules.correspondence import permissions as MP
from modules.correspondence.services import mail as mails
from omni.testing import EntityFactory, PositionFactory, UnitFactory, contact, holder

PDF = b"%PDF-1.4\n%%EOF\n"


@pytest.fixture
def setup(db):
    hall = EntityFactory()
    sg = UnitFactory(entity=hall)
    clerk = holder(PositionFactory(unit=sg), MP.VIEW, MP.ADD, AP.VIEW, AP.ADD)
    archivist = holder(PositionFactory(unit=sg), AP.MANAGE_PLAN, AP.VIEW)
    nobody = holder(PositionFactory(unit=sg), MP.VIEW)  # sees the mail, cannot file documents
    mail = mails.register_mail(actor=clerk, entity_id=hall.id, direction="in", correspondent_id=contact(hall).id,
                               subject="Budget", date=dt.date(2026, 11, 20), confidential=True)
    client = APIClient()
    client.force_authenticate(clerk)
    return hall, clerk, archivist, nobody, mail, client


def upload():
    return SimpleUploadedFile("scan.pdf", PDF)


def test_inactive_until_archives_configured(setup):
    hall, clerk, archivist, nobody, mail, client = setup
    url = f"/api/v1/correspondence/mails/{mail.id}/documents"
    assert client.get(url).json() == {"configured": False, "documents": []}
    r = client.post(url, {"node_id": 1, "file": upload()}, format="multipart")
    assert r.status_code == 422 and "configur" in str(r.json())


def test_attach_files_in_archives_with_mail_as_origin(setup):
    hall, clerk, archivist, nobody, mail, client = setup
    node = archives.save_node(actor=archivist, entity_id=hall.id, code="1.2", title="Courrier",
                              retention_rule_id=rule_for(hall.id, 5, "destroy").id)
    url = f"/api/v1/correspondence/mails/{mail.id}/documents"
    r = client.post(url, {"node_id": node.id, "file": upload()}, format="multipart")
    assert r.status_code == 201, r.json()
    doc = r.json()
    assert (doc["source_type"], doc["source_label"], doc["confidential"]) == ("correspondence.mail", mail.number, True)
    assert doc["masked"] is True  # confidential mail → confidential document; the clerk lacks the right to read it
    listing = client.get(url).json()
    assert listing["configured"] is True and [d["id"] for d in listing["documents"]] == [doc["id"]]


def test_attach_needs_archives_right(setup):
    hall, clerk, archivist, nobody, mail, client = setup
    node = archives.save_node(actor=archivist, entity_id=hall.id, code="1", title="Courrier", retention_rule_id=rule_for(hall.id, 1, "destroy").id)
    other = APIClient()
    other.force_authenticate(nobody)
    r = other.post(f"/api/v1/correspondence/mails/{mail.id}/documents", {"node_id": node.id, "file": upload()},
                   format="multipart")
    assert r.status_code == 403
