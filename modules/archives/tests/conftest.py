"""A town hall with an archivist, an agent, a reader, an outsider, and a configured filing plan."""
from __future__ import annotations
from modules.archives.testing import rule_for

import datetime as dt
from types import SimpleNamespace

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from modules.archives import permissions as P
from modules.archives.services import archive as svc
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder

PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


def pdf(name: str = "lettre.pdf", content: bytes = PDF) -> SimpleUploadedFile:
    return SimpleUploadedFile(name, content, content_type="application/pdf")


@pytest.fixture
def records(db):
    hall = EntityFactory(name="Mairie de Douala 1er")
    other = EntityFactory(name="Mairie de Yaoundé 2e")
    sg = UnitFactory(entity=hall, name="Secrétariat général")
    archivist = holder(PositionFactory(unit=sg, title="Archiviste"), *P.ALL)
    agent = holder(PositionFactory(unit=sg, title="Agent"), P.VIEW, P.ADD, P.CHANGE)
    reader = holder(PositionFactory(unit=sg, title="Maire"), P.VIEW)
    outsider = holder(PositionFactory(unit=UnitFactory(entity=other), title="Agent Yaoundé"), *P.ALL)

    admin_node = svc.save_node(actor=archivist, entity_id=hall.id, code="1", title="Administration générale",
                               retention_rule_id=rule_for(hall.id, 10, "review").id)
    mail_node = svc.save_node(actor=archivist, entity_id=hall.id, code="1.2", title="Courrier", parent_id=admin_node.id,
                              retention_rule_id=rule_for(hall.id, 5, "destroy").id)
    council = svc.save_node(actor=archivist, entity_id=hall.id, code="2", title="Délibérations du conseil",
                            retention_rule_id=rule_for(hall.id, 0, "keep").id)

    def file(title="Lettre du ministère", node=mail_node, actor=None, upload=None, **kw):
        return svc.file_document(actor=actor or agent, entity_id=hall.id, node_id=node.id, title=title,
                                 upload=upload or pdf(), document_date=dt.date(2026, 11, 20), **kw)

    return SimpleNamespace(hall=hall, other=other, archivist=archivist, agent=agent, reader=reader,
                           outsider=outsider, admin_node=admin_node, mail_node=mail_node, council=council, file=file)


def api_as(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client
