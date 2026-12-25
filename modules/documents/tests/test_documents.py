"""Module 121 — substitution, templates, letterhead, PDF, numbering, API, integrations."""
from __future__ import annotations

import datetime as dt

import pytest
from django.core.exceptions import ValidationError
from django.db import transaction
from rest_framework.test import APIClient

from modules.documents import registry, services
from modules.documents.models import DocumentTemplate, Letterhead
from modules.documents.pdf import wrap
from omni.core.permissions import PermissionDenied
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder

CODE = "test_letter"


@pytest.fixture(autouse=True)
def letter_spec():
    registry.define(CODE, module="tests", name="Lettre", subject="Objet {{ ref }}",
                    body="Bonjour {{ person.name }},\nVotre dossier {{ ref }} du {{ day }}.\n{{ entity.name }}",
                    fields={"person.name": "Nom", "ref": "Référence", "day": "Date"},
                    sample={"person": {"name": "Awa"}, "ref": "R-1", "day": "01/01/2026"})
    yield
    registry._SPECS.pop(CODE, None)


@pytest.fixture
def org(db):
    entity = EntityFactory(name="Mairie de Douala 1er", code="DLA1")
    unit = UnitFactory(entity=entity)
    admin = holder(PositionFactory(unit=unit), services.ADMIN)
    clerk = holder(PositionFactory(unit=unit))
    outsider = holder(PositionFactory(unit=UnitFactory(entity=EntityFactory())), services.ADMIN)
    return type("Org", (), dict(entity=entity, admin=admin, clerk=clerk, outsider=outsider))


def test_a01_fill_fields_dates_and_unknown():
    out = services.fill("{{ a.b }}-{{missing}}-{{ d }}-{{ a.b.c }}", {"a": {"b": "x"}, "d": dt.date(2026, 11, 29)})
    assert out == "x--29/11/2026-"


def test_a01_no_code_execution():
    ctx = {"a": {"__class__": "nope"}}
    assert services.fill("{{ a.__class__ }}", ctx) == "nope"       # dictionary key only, never an attribute
    assert services.fill("{{ ''.__class__ }}", {}) == "{{ ''.__class__ }}"   # not a placeholder at all
    with pytest.raises(ValidationError):
        services.validate_body("{% load x %}")
    with pytest.raises(ValidationError):
        services.validate_body("   ")


def test_wrap_keeps_paragraphs_and_cuts_long_words():
    lines = wrap("un deux trois quatre\n\n" + "x" * 50, width=60, size=10)
    assert lines[0] == "un deux" and "" in lines
    assert all(len(line) <= 12 for line in lines)


def test_a02_render_text_default_then_entity_version(org):
    subject, body = services.render_text(entity_id=org.entity.pk, code=CODE,
                                         context={"person": {"name": "Paul"}, "ref": "D-7", "day": "x"})
    assert subject == "Objet D-7" and body.startswith("Bonjour Paul,") and body.endswith("Mairie de Douala 1er")
    services.save_template(actor=org.admin, entity_id=org.entity.pk, code=CODE, subject="S {{ ref }}",
                           body="Cher {{ person.name }} — {{ today }}")
    subject, body = services.render_text(entity_id=org.entity.pk, code=CODE, context={"person": {"name": "Paul"},
                                                                                       "ref": "D-7"})
    assert subject == "S D-7" and body.startswith("Cher Paul — ")
    services.reset_template(actor=org.admin, entity_id=org.entity.pk, code=CODE)
    assert not DocumentTemplate.objects.exists()
    assert services.current(org.entity.pk, CODE)[2] is False


def test_a06_template_rules(org):
    with pytest.raises(PermissionDenied):
        services.save_template(actor=org.clerk, entity_id=org.entity.pk, code=CODE, subject="", body="x")
    with pytest.raises(ValidationError, match="salary"):
        services.save_template(actor=org.admin, entity_id=org.entity.pk, code=CODE, subject="", body="{{ salary }}")
    with pytest.raises(LookupError):
        services.save_template(actor=org.admin, entity_id=org.entity.pk, code="nope", subject="", body="x")


def test_a05_letterhead_rules_and_c01(org):
    from modules.documents.settings import letterhead_filled
    assert letterhead_filled(org.entity.pk) is False
    with pytest.raises(PermissionDenied):
        services.save_letterhead(actor=org.clerk, entity_id=org.entity.pk, title="", lines="", footer="")
    with pytest.raises(ValidationError):
        services.save_letterhead(actor=org.admin, entity_id=org.entity.pk, title="", lines="1\n2\n3\n4\n5", footer="")
    with pytest.raises(ValidationError):
        services.save_letterhead(actor=org.admin, entity_id=org.entity.pk, title="", lines="", footer="1\n2\n3\n4")
    services.save_letterhead(actor=org.admin, entity_id=org.entity.pk, title="Commune de Douala 1er",
                             lines="BP 100 Douala", footer="Collectivité territoriale décentralisée")
    assert letterhead_filled(org.entity.pk) is True


def test_a03_pdf_has_letterhead_body_mentions_and_pages(org):
    services.save_letterhead(actor=org.admin, entity_id=org.entity.pk, title="Commune de Douala 1er",
                             lines="BP 100 Douala", footer="Mentions légales XYZ")
    pdf = services.render_pdf(entity_id=org.entity.pk, code=CODE,
                              context={"person": {"name": "Éloïse"}, "ref": "R-9", "day": "x"})
    assert pdf.startswith(b"%PDF-1.4") and pdf.rstrip().endswith(b"%%EOF")
    for text in ("Commune de Douala 1er", "BP 100 Douala", "Mentions légales XYZ", "Objet R-9", "Bonjour Éloïse,"):
        assert text.encode("cp1252") in pdf, text
    long = services.render_pdf(entity_id=org.entity.pk, body="ligne\n" * 200, title="Long")
    assert long.count(b"/Type /Page ") >= 3 and b"(1/" in long


def test_a04_legal_number_is_gap_free(org):
    with transaction.atomic():
        a = services.legal_number(entity_id=org.entity.pk, name="tests.letter", pattern="L-{ENTITY}-{YYYY}-{SEQ:3}",
                                  on=dt.date(2026, 5, 1))
        b = services.legal_number(entity_id=org.entity.pk, name="tests.letter", pattern="L-{ENTITY}-{YYYY}-{SEQ:3}",
                                  on=dt.date(2026, 5, 1))
    assert (a, b) == ("L-DLA1-2026-001", "L-DLA1-2026-002")


def test_registry_refuses_a_code_owned_by_another_module():
    with pytest.raises(ValueError):
        registry.define(CODE, module="other", name="x", subject="", body="x")
    assert registry.spec("correspondence_receipt").module == "correspondence"


def api(user) -> APIClient:
    c = APIClient()
    c.force_authenticate(user)
    return c


def test_api_letterhead_templates_preview(org):
    e = org.entity.pk
    r = api(org.admin).put(f"/api/v1/documents/letterhead?entity={e}",
                           {"title": "Commune", "lines": "BP 1", "footer": "Mentions"}, format="json")
    assert r.status_code == 200 and r.json()["can_edit"] is True
    assert api(org.clerk).get(f"/api/v1/documents/letterhead?entity={e}").json()["footer"] == "Mentions"
    assert api(org.clerk).put(f"/api/v1/documents/letterhead?entity={e}", {"title": "x"},
                              format="json").status_code == 403
    assert api(org.outsider).get(f"/api/v1/documents/letterhead?entity={e}").status_code == 404
    assert api(org.admin).get("/api/v1/documents/letterhead").status_code == 422

    rows = api(org.admin).get(f"/api/v1/documents/templates?entity={e}").json()["templates"]
    assert {"correspondence_receipt", CODE} <= {t["code"] for t in rows}
    r = api(org.admin).put(f"/api/v1/documents/templates/{CODE}?entity={e}", {"subject": "S", "body": "B {{ ref }}"},
                           format="json")
    assert r.status_code == 200
    assert api(org.admin).put(f"/api/v1/documents/templates/{CODE}?entity={e}", {"body": "{{ x }}"},
                              format="json").status_code == 422
    assert api(org.admin).put(f"/api/v1/documents/templates/zzz?entity={e}", {"body": "x"},
                              format="json").status_code == 404
    pdf = api(org.admin).post(f"/api/v1/documents/templates/{CODE}/preview?entity={e}", {}, format="json")
    assert pdf.status_code == 200 and pdf["Content-Type"] == "application/pdf" and b"B R-1" in pdf.content
    draft = api(org.admin).post(f"/api/v1/documents/templates/{CODE}/preview?entity={e}",
                                {"subject": "Brouillon {{ ref }}", "body": "Essai {{ person.name }}"}, format="json")
    assert b"Essai Awa" in draft.content and b"Brouillon R-1" in draft.content
    assert api(org.clerk).post(f"/api/v1/documents/templates/{CODE}/preview?entity={e}", {},
                               format="json").status_code == 403
    assert api(org.admin).delete(f"/api/v1/documents/templates/{CODE}?entity={e}").status_code == 204
    assert not DocumentTemplate.objects.exists()
    assert Letterhead.objects.count() == 1
