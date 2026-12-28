import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image as PILImage

from addons.products_images import services as s
from addons.products_images.models import Image
from modules.products import permissions as P
from modules.products import services as svc
from omni.sector import RuleError
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder

pytestmark = pytest.mark.django_db


def _png(w=40, h=30, fmt="PNG"):
    buf = io.BytesIO()
    PILImage.new("RGB", (w, h), "red").save(buf, fmt)
    return SimpleUploadedFile(f"x.{fmt.lower()}", buf.getvalue(), content_type=f"image/{fmt.lower()}")


def test_gallery(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    ent = EntityFactory()
    mgr = holder(PositionFactory(unit=UnitFactory(entity=ent)), *P.ALL)
    p = svc.create_product(actor=mgr, entity_id=ent.id, name="Chaise")
    a = Image.objects.create(product=p, file=_png())
    assert a.is_main and (a.width, a.height) == (40, 30)
    b = Image.objects.create(product=p, file=_png(), is_main=True)
    a.refresh_from_db()
    assert b.is_main and not a.is_main and s.gallery(p)[0]["id"] == b.pk
    with pytest.raises(RuleError):
        Image.objects.create(product=p, file=_png(5000, 10))
    with pytest.raises(RuleError):
        Image.objects.create(product=p, file=_png(fmt="GIF"))
    bad = SimpleUploadedFile("x.png", b"not an image", content_type="image/png")
    with pytest.raises(RuleError):
        Image.objects.create(product=p, file=bad)
