"""Core collaboration on any record: thread, followers, activities, attachments."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from modules.sales import services as sales
from omni.sector_testing import shop_world
from omni.testing import PositionFactory, UnitFactory, holder

pytestmark = pytest.mark.django_db


def _client(user):
    from rest_framework.authtoken.models import Token
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get_or_create(user=user)[0].key}")
    return c


def test_thread_activities_attachments(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    w = shop_world()
    unit = UnitFactory(entity=w.entity)
    reader = holder(PositionFactory(unit=unit, title="Lecteur"), "sales.view")
    other = holder(PositionFactory(unit=unit, title="Collègue"), "sales.view")
    nobody = holder(PositionFactory(unit=unit, title="Stagiaire"))
    inv = sales.create_invoice(entity=w.entity, lines=[{"label": "A", "unit_price": 1000}])
    url = f"/api/v1/sales/sales-documents/{inv.pk}"
    c = _client(reader)

    assert _client(nobody).get(f"{url}/thread").status_code == 404
    assert c.post(f"{url}/thread", {"text": ""}, format="json").status_code == 400
    r = c.post(f"{url}/thread", {"text": "Bonjour", "kind": "comment"}, format="json")
    assert r.status_code == 200 and r.json()["following"] and r.json()["messages"][0]["body"] == "Bonjour"

    r = c.post(f"{url}/activities", {"summary": "Appeler", "kind": "call", "due_date": "2020-01-01",
                                     "assignee_id": other.pk}, format="json")
    assert r.status_code == 201
    act = r.json()["activities"][0]
    assert act["late"] and act["assignee_id"] == other.pk
    assert {f["id"] for f in r.json()["followers"]} == {reader.pk, other.pk}
    mine = _client(other).get("/api/v1/me/activities").json()["data"]
    assert mine[0]["summary"] == "Appeler" and mine[0]["endpoint"] == "sales/sales-documents"
    r = _client(other).post(f"{url}/activities/{act['id']}/done", {"feedback": "Fait"}, format="json")
    assert not r.json()["activities"] and r.json()["done"][0]["feedback"] == "Fait"
    assert r.json()["messages"][0]["body"].startswith("✓")

    r = c.post(f"{url}/attachments", {"file": SimpleUploadedFile("devis.txt", b"abc", "text/plain")})
    assert r.status_code == 201
    att = r.json()["attachments"][0]
    assert att["name"] == "devis.txt" and att["size"] == 3
    assert b"".join(c.get(f"{url}/attachments/{att['id']}").streaming_content) == b"abc"
    assert _client(other).delete(f"{url}/attachments/{att['id']}").status_code == 403
    assert not c.delete(f"{url}/attachments/{att['id']}").json()["attachments"]

    r = c.post(f"{url}/follow", {"follow": False}, format="json")
    assert not r.json()["following"]

