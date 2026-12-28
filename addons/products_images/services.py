"""Product images.

RG01 — JPEG, PNG or WebP only, at most P01 kilobytes (2 048) and P02 pixels on the long side (4 000); width,
       height and size are recorded.
RG02 — one main image per article: setting one unsets the others; the first image of an article is main.
RG03 — at most P03 images per article (12).
RG04 — `gallery(product)` and `GET products_images/gallery?product=` give the ordered list (main first).
"""
from __future__ import annotations

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.http import JsonResponse
from PIL import Image as PILImage

from omni.core.settings import get_setting
from omni.sector import RuleError

from .models import Image

FORMATS = {"JPEG", "PNG", "WEBP"}


def _setting(entity_id, key, default):
    try:
        return int(get_setting("products_images", key, entity=entity_id) or default)
    except Exception:  # noqa: BLE001
        return default


@receiver(pre_save, sender=Image)
def _check(sender, instance: Image, **_):
    im = instance
    im.entity_id = im.product.entity_id
    if not im.pk and Image.objects.filter(product=im.product).count() >= _setting(im.entity_id, "max_images", 12):
        raise RuleError("RG03", "This article already has the maximum number of images.", "file")
    f = im.file
    if f and (not im.pk or not getattr(f, "_committed", True)):
        size = getattr(f, "size", 0) or 0
        if size > _setting(im.entity_id, "max_kb", 2048) * 1024:
            raise RuleError("RG01", "This image is too heavy.", "file")
        try:
            f.seek(0)
            with PILImage.open(f) as pic:
                fmt, (w, h) = pic.format, pic.size
            f.seek(0)
        except Exception as e:  # noqa: BLE001
            raise RuleError("RG01", "This file is not a readable image.", "file") from e
        if fmt not in FORMATS:
            raise RuleError("RG01", "JPEG, PNG or WebP expected.", "file")
        if max(w, h) > _setting(im.entity_id, "max_pixels", 4000):
            raise RuleError("RG01", "This image is too large.", "file")
        im.width, im.height, im.size = w, h, size
    if not Image.objects.filter(product=im.product).exclude(pk=im.pk).exists():
        im.is_main = True


@receiver(post_save, sender=Image)
def _main(sender, instance: Image, **_):
    if instance.is_main:
        Image.objects.filter(product=instance.product, is_main=True).exclude(pk=instance.pk).update(is_main=False)


def gallery(product) -> list[dict]:
    return [{"id": i.pk, "url": i.file.url, "alt": i.alt or product.name, "main": i.is_main, "width": i.width,
             "height": i.height} for i in Image.objects.filter(product=product)]


def gallery_view(request):
    from omni.api import _auth
    from omni.core.permissions import has_perm
    if denied := _auth(request):
        return denied
    from modules.products.models import Product
    p = Product.objects.filter(pk=request.GET.get("product")).first()
    if p is None or not has_perm(request.user, "products_images.view", entity_id=p.entity_id):
        return JsonResponse({"detail": "not found"}, status=404)
    return JsonResponse({"results": gallery(p)})
