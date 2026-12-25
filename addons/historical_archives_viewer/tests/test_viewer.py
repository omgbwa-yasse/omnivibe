"""Viewer: pages in order (access copies first), TIFF to JPEG, width bound, watermark, access rules, stats."""
# ruff: noqa: F811
from __future__ import annotations

import io

import pytest
from django.core.exceptions import ValidationError
from PIL import Image
from rest_framework.test import APIClient

from addons.historical_archives_portal.tests.test_portal import setp, unit, w  # noqa: F401
from addons.historical_archives_viewer import services as s
from addons.historical_archives_viewer.models import Consultation
from modules.historical_archives import services as ha
from omni.core.settings import set_setting
from omni.testing import UserFactory

pytestmark = pytest.mark.django_db


def tiff(w_=1200, h=900) -> bytes:
    b = io.BytesIO()
    Image.new("RGB", (w_, h), (120, 90, 60)).save(b, "TIFF")
    return b.getvalue()


@pytest.fixture
def v(w):
    w.p1 = ha.add_digital_object(unit=w.open, filename="f002.tif", content=tiff(), mime_type="image/tiff",
                                 actor=w.manager, origin="digitization")
    w.p0 = ha.add_digital_object(unit=w.open, filename="f001.tif", content=tiff(), mime_type="image/tiff",
                                 actor=w.manager, origin="digitization")
    w.pdf = ha.add_digital_object(unit=w.open, filename="f003.pdf", content=b"%PDF-1.4 x", mime_type="application/pdf",
                                  actor=w.manager, origin="digitization")
    w.secret = ha.add_digital_object(unit=w.closed, filename="dossier.tif", content=tiff(), mime_type="image/tiff",
                                     actor=w.manager, origin="digitization")
    w.admin = UserFactory(is_superuser=True)
    return w


def test_pages_in_order_and_neighbours(v):
    d = s.pages(s.staff_unit(v.admin, v.open.pk), public=False)
    assert [p["filename"] for p in d["pages"]] == ["f001.tif", "f002.tif", "f003.pdf"]
    assert [p["kind"] for p in d["pages"]] == ["image", "image", "pdf"] and d["next"]["id"] == v.closed.pk
    pub = s.pages(s.public_unit(v.a.pk, v.open.pk), public=True)
    assert pub["next"] is None                      # the closed unit is not shown outside


def test_tiff_becomes_bounded_jpeg_and_watermark(v):
    set_setting("historical_archives_viewer", "max_width", 600, actor=v.admin, target_id=v.a.pk)
    _, data, ctype = s.staff_file(v.admin, v.open.pk, v.p0.pk, 5000)
    im = Image.open(io.BytesIO(data))
    assert ctype == "image/jpeg" and im.format == "JPEG" and im.width == 600
    _, thumb, _ = s.staff_file(v.admin, v.open.pk, v.p0.pk, 200)
    assert Image.open(io.BytesIO(thumb)).width == 200
    set_setting("historical_archives_viewer", "watermark", "Archives de Kribi", actor=v.admin, target_id=v.a.pk)
    _, marked, _ = s.public_file(v.a.pk, v.open.pk, v.p0.pk, None, "1.2.3.4")
    assert marked != data
    assert Consultation.objects.filter(channel="portal").count() == 1      # thumbnails are not counted
    assert Consultation.objects.filter(channel="staff").count() == 1


def test_access_rules_inside_and_outside(v):
    with pytest.raises(ValidationError):
        s.public_unit(v.a.pk, v.closed.pk)
    with pytest.raises(ValidationError):
        s.public_unit(v.a.pk, v.draft.pk)
    reader = UserFactory()
    with pytest.raises(Exception):  # noqa: B017 - omni PermissionDenied
        s.staff_unit(reader, v.open.pk)
    assert s.staff_unit(v.admin, v.closed.pk) == v.closed      # derogation right
    with pytest.raises(ValidationError):
        s.staff_file(v.admin, v.open.pk, v.secret.pk, None)  # a file of another unit


def test_public_api_and_stats(v):
    c = APIClient()
    base = f"/api/v1/historical_archives_viewer/public/{v.a.pk}/units"
    assert c.get(f"{base}/{v.open.pk}").json()["pages"][0]["filename"] == "f001.tif"
    r = c.get(f"{base}/{v.open.pk}/files/{v.p0.pk}?w=800")
    assert r.status_code == 200 and r["Content-Type"] == "image/jpeg" and r["Content-Disposition"].startswith("inline")
    assert c.get(f"{base}/{v.closed.pk}").status_code == 404
    r = c.get(f"{base}/{v.open.pk}/files/{v.pdf.pk}")
    assert r["Content-Type"] == "application/pdf"
    st = s.stats(v.admin, v.a.pk)
    assert st["portal"] == 2 and st["top"][0]["id"] == v.open.pk and st["units"]
