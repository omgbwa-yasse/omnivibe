"""Add-on helpdesk_knowledge_base: articles, suggestion, public page."""

import pytest
from django.core.exceptions import ValidationError
from django.test import Client

from addons.helpdesk_knowledge_base import services as s
from modules.helpdesk.tests.conftest import office  # noqa: F401
from omni.core.permissions import PermissionDenied
from omni.vertical_testing import client as api_as

pytestmark = pytest.mark.django_db


def test_articles_suggest_and_public(office):  # noqa: F811
    with pytest.raises(PermissionDenied):
        s.save(actor=office.alice, entity_id=office.ent.pk, title="x", body="y")
    with pytest.raises(ValidationError):
        s.save(actor=office.manager, entity_id=office.ent.pk, title="", body="y")
    a = s.save(
        actor=office.manager,
        entity_id=office.ent.pk,
        title="Mon ordinateur ne démarre pas",
        body="Vérifiez le câble d'alimentation.",
        is_public=True,
        category_id=office.hardware.pk,
    )
    b = s.save(
        actor=office.manager,
        entity_id=office.ent.pk,
        title="Mon ordinateur ne démarre pas",
        body="Interne : réinitialiser le BIOS.",
    )
    assert a.slug == "mon-ordinateur-ne-demarre-pas" and b.slug.endswith("-2")
    r = api_as(office.alice).get(f"/api/v1/helpdesk_kb/suggest?entity={office.ent.pk}&q=ordinateur demarre")
    assert r.status_code == 200, r.content
    assert len(r.json()["data"]) == 2
    anon = Client()
    r = anon.get(f"/api/v1/helpdesk_kb/public/{office.ent.pk}")
    assert [x["slug"] for x in r.json()["data"]] == [a.slug]
    assert anon.get(f"/api/v1/helpdesk_kb/public/{office.ent.pk}/{b.slug}").status_code == 404
    assert anon.get(f"/api/v1/helpdesk_kb/public/{office.ent.pk}/{a.slug}").json()["body"].startswith("Vérifiez")
    anon.post(
        f"/api/v1/helpdesk_kb/public/{office.ent.pk}/{a.slug}/vote",
        '{"helpful": true}',
        content_type="application/json",
    )
    a.refresh_from_db()
    assert a.views == 1 and a.helpful == 1
    assert api_as(office.outsider).get(f"/api/v1/helpdesk_kb/articles?entity={office.ent.pk}").status_code == 403
