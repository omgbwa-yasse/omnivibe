"""Core storage spaces: several per entity, assigned per application or need; files follow them."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from modules.sales import services as sales
from omni import storage
from omni.core.models import RecordAttachment, StorageSpace
from omni.sector_testing import shop_world
from omni.testing import PositionFactory, UnitFactory, holder

pytestmark = pytest.mark.django_db


def _client(user):
    from rest_framework.authtoken.models import Token
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get_or_create(user=user)[0].key}")
    return c


def test_spaces_assignments_and_attachments(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    w = shop_world()
    unit = UnitFactory(entity=w.entity)
    admin = holder(PositionFactory(unit=unit, title="DSI"), "organizations.manage_structure", "sales.view")
    clerk = holder(PositionFactory(unit=unit, title="Agent"), "sales.view")
    c = _client(admin)

    assert _client(clerk).post("/api/v1/storage/spaces", {"entity_id": w.entity.pk, "name": "x", "provider": "local"},
                               format="json").status_code == 403
    assert c.post("/api/v1/storage/spaces", {"entity_id": w.entity.pk, "name": "S3", "provider": "nope"},
                  format="json").status_code == 400
    r = c.post("/api/v1/storage/spaces", {"entity_id": w.entity.pk, "name": "Disque ventes", "provider": "local"},
               format="json")
    assert r.status_code == 201 and r.json()["last_check_ok"] is True
    sid = r.json()["id"]
    assert storage.for_app(w.entity.pk, "sales")[0] is None  # nothing assigned, no default: local disk

    r = c.post("/api/v1/storage/assignments", {"entity_id": w.entity.pk, "app": "sales", "purpose": "attachments",
                                                "space_id": sid}, format="json")
    assert r.json()["data"][0]["space"] == "Disque ventes"
    assert storage.for_app(w.entity.pk, "sales", "attachments")[0].pk == sid
    assert storage.for_app(w.entity.pk, "sales")[0] is None  # other needs of the app: default rule

    inv = sales.create_invoice(entity=w.entity, lines=[{"label": "A", "unit_price": 1000}])
    url = f"/api/v1/sales/sales-documents/{inv.pk}"
    r = c.post(f"{url}/attachments", {"file": SimpleUploadedFile("bon.txt", b"xyz", "text/plain")})
    att = RecordAttachment.objects.get()
    assert att.where == f"space:{sid}" and att.storage_ref and not att.file
    assert b"".join(c.get(f"{url}/attachments/{att.id}").streaming_content) == b"xyz"

    assert c.delete(f"/api/v1/storage/spaces/{sid}").status_code == 409  # still assigned
    r = c.patch(f"/api/v1/storage/spaces/{sid}", {"is_default": True}, format="json")
    assert r.json()["is_default"] is True
    assert StorageSpace.objects.get(pk=sid).is_default
    assert storage.for_app(w.entity.pk, "hotel")[0].pk == sid  # the default space serves every other app
