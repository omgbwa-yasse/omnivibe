"""Module 122 — one query across the modules, filtered by each module's rights and confidentiality."""
from __future__ import annotations

import datetime as dt

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework.test import APIClient

from modules.archives import permissions as AP
from modules.archives.services import archive as archives
from modules.calendar import permissions as CP
from modules.calendar.services import calendar as cal
from modules.contacts import permissions as KP
from modules.contacts.models import Contact
from modules.correspondence import permissions as MP
from modules.correspondence.services import mail as mails
from modules.tasks import permissions as TP
from modules.tasks.services import task as tasks
from omni import search as registry
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder

PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


@pytest.fixture
def hall(db):
    entity = EntityFactory(name="Mairie")
    unit = UnitFactory(entity=entity)
    boss = holder(PositionFactory(unit=unit), KP.VIEW, KP.ADD, MP.VIEW, MP.ADD, MP.VIEW_CONFIDENTIAL, TP.VIEW,
                  TP.ADD, *AP.ALL, CP.VIEW, CP.ADD)
    clerk = holder(PositionFactory(unit=unit), KP.VIEW, MP.VIEW, TP.VIEW, AP.VIEW, CP.VIEW, CP.ADD)
    outsider = holder(PositionFactory(unit=UnitFactory(entity=EntityFactory())), KP.VIEW, MP.VIEW, TP.VIEW,
                      AP.VIEW, CP.VIEW)
    marie = Contact.objects.create(entity=entity, kind=Contact.Kind.PERSON, name="Marie Lumière",
                                   email="secret-lumiere@example.org")
    public = mails.register_mail(actor=boss, entity_id=entity.pk, direction="in", correspondent_id=marie.pk,
                                 subject="Lumière publique du quartier")
    secret = mails.register_mail(actor=boss, entity_id=entity.pk, direction="in", correspondent_id=marie.pk,
                                 subject="Lumière sur un litige foncier", confidential=True)
    tasks.create_task(actor=boss, entity_id=entity.pk, title="Réparer la lumière du hall")
    node = archives.save_node(actor=boss, entity_id=entity.pk, code="1", title="Courrier", retention_years=5,
                              final_action="destroy")
    for title, conf in (("Plan lumière 2026", False), ("Lumière : rapport d'enquête", True)):
        archives.file_document(actor=boss, entity_id=entity.pk, node_id=node.id, title=title, confidential=conf,
                               upload=SimpleUploadedFile("a.pdf", PDF, content_type="application/pdf"),
                               document_date=dt.date(2026, 11, 20))
    start = timezone.now() + dt.timedelta(days=1)
    cal.create_event(actor=boss, entity_id=entity.pk, title="Réunion lumière", start=start,
                     end=start + dt.timedelta(hours=1))
    cal.create_event(actor=boss, entity_id=entity.pk, title="Lumière privée", start=start,
                     end=start + dt.timedelta(hours=1), visibility="private")
    return type("H", (), dict(entity=entity, boss=boss, clerk=clerk, outsider=outsider, public=public,
                              secret=secret))


def titles(results: dict, module: str) -> list[str]:
    return [h["title"] for h in results.get(module, [])]


def test_one_query_across_every_module(hall):
    r = registry.search(user=hall.boss, query="lumière", limit=10)
    assert set(r) == {"contacts", "correspondence", "tasks", "archives", "calendar"}
    assert titles(r, "contacts") == ["Marie Lumière"]
    assert len(r["correspondence"]) == 2 and all(h["link"].startswith("/mail/") for h in r["correspondence"])
    assert len(titles(r, "archives")) == 2
    assert set(titles(r, "calendar")) == {"Réunion lumière", "Lumière privée"}     # own private event


def test_masked_fields_are_never_searched(hall):
    r = registry.search(user=hall.clerk, query="lumière", limit=10)
    assert [h["title"] for h in r["correspondence"]] == [f"{hall.public.number} — Lumière publique du quartier"]
    assert titles(r, "archives") == ["Plan lumière 2026"]
    assert titles(r, "calendar") == ["Réunion lumière"]
    assert registry.search(user=hall.clerk, query="secret-lumiere", limit=10) == {}   # email not searched
    by_number = registry.search(user=hall.clerk, query=hall.secret.number, limit=10)["correspondence"]
    [hit] = by_number
    assert hit["title"].startswith(hall.secret.number) and "litige" not in hit["title"]


def test_isolation_between_entities(hall):
    assert registry.search(user=hall.outsider, query="lumière", limit=10) == {}


def test_short_query_module_filter_and_failing_provider(hall, monkeypatch):
    assert registry.search(user=hall.boss, query=" l ", limit=5) == {}
    assert set(registry.search(user=hall.boss, query="lumière", only="tasks")) == {"tasks"}

    def boom(**kw):
        raise RuntimeError("bug")
    monkeypatch.setitem(registry._providers, "tasks", boom)
    r = registry.search(user=hall.boss, query="lumière", limit=5)
    assert "tasks" not in r and "contacts" in r


def test_api(hall):
    c = APIClient()
    c.force_authenticate(hall.clerk)
    body = c.get("/api/v1/search", {"q": "lumière", "limit": "1"}).json()
    assert body["query"] == "lumière" and "calendar" in body["modules"]
    assert all(len(v) == 1 for v in body["results"].values())
    assert c.get("/api/v1/search", {"q": "lumière", "limit": "abc"}).status_code == 200
    assert APIClient().get("/api/v1/search", {"q": "x"}).status_code in (401, 403)
