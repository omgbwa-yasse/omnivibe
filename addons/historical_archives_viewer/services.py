"""Pages of a unit, light images and consultation notes."""
from __future__ import annotations

import datetime as dt
import hashlib
import io

from django.core.exceptions import ValidationError
from django.db.models import Count
from django.utils import timezone

from modules.historical_archives import services as ha
from modules.historical_archives import storage
from modules.historical_archives.models import DescriptionUnit, DigitalObject
from omni.core.activation import is_enabled
from omni.core.permissions import ensure_perm, has_perm
from omni.core.settings import get_setting

NAME = "historical_archives_viewer"
M = "historical_archives"
THUMB = 240


def conf(key: str, entity_id: int):
    return get_setting(NAME, key, entity=entity_id)


def kind(o: DigitalObject) -> str:
    mt = (o.mime_type or "").lower()
    if mt.startswith("image/") and mt != "image/svg+xml":
        return "image"
    if mt == "application/pdf":
        return "pdf"
    if mt.startswith("audio/"):
        return "audio"
    if mt.startswith("video/"):
        return "video"
    return "other"


def _served(u: DescriptionUnit):
    """Access copies when they exist, else the masters — as the portal serves them (RG42)."""
    qs = u.digital_objects.filter(archived_at__isnull=True)
    return qs.filter(role="access") if qs.filter(role="access").exists() else qs


# ── who may read ─────────────────────────────────────────────────────────────────────────────────────────────
def staff_unit(actor, pk) -> DescriptionUnit:
    u = DescriptionUnit.objects.filter(pk=pk).select_related("level").first()
    if u is None:
        raise ValidationError({"unit": "Unité introuvable."})
    ensure_perm(actor, f"{M}.view_digitalobject", entity_id=u.entity_id)
    if not is_enabled(NAME, u.entity_id):
        raise ValidationError({"unit": "Visionneuse non installée pour cette entité."})
    if not ha.is_open(u) and not has_perm(actor, f"{M}.derogate_readingrequest", entity_id=u.entity_id):
        raise ValidationError({"unit": "Unité pas encore communicable."})
    return u


def public_unit(entity_id: int, pk) -> DescriptionUnit:
    if not (is_enabled(NAME, entity_id) and is_enabled("historical_archives_portal", entity_id)):
        raise ValidationError({"unit": "Introuvable."})
    from addons.historical_archives_portal import services as portal
    u = DescriptionUnit.objects.filter(pk=pk, entity_id=entity_id).select_related("level").first()
    if u is None or not portal.enabled(entity_id) or not portal.is_visible(u):
        raise ValidationError({"unit": "Introuvable."})
    return u


def _object(u: DescriptionUnit, pk) -> DigitalObject:
    o = _served(u).filter(pk=pk).first()
    if o is None:
        raise ValidationError({"file": "Introuvable."})
    return o


# ── pages ────────────────────────────────────────────────────────────────────────────────────────────────────
def _neighbours(u: DescriptionUnit, public: bool) -> dict:
    sib = DescriptionUnit.objects.filter(entity_id=u.entity_id, parent_id=u.parent_id, archived_at=None) \
        .order_by("order", "reference_code")
    if public:
        from addons.historical_archives_portal import services as portal
        ok = [x for x in sib if portal.is_visible(x)]
    else:
        ok = list(sib)
    ids = [x.pk for x in ok]
    i = ids.index(u.pk) if u.pk in ids else -1

    def pick(j: int) -> dict:
        return {"id": ok[j].pk, "reference_code": ok[j].reference_code, "title": ok[j].title[:120]}

    return {"previous": pick(i - 1) if i > 0 else None, "next": pick(i + 1) if 0 <= i < len(ok) - 1 else None}


def pages(u: DescriptionUnit, *, public: bool) -> dict:
    files = list(_served(u).order_by("filename", "pk"))
    allow = True
    if public:
        from addons.historical_archives_portal import services as portal
        allow = bool(portal._p("portal.allow_download", u.entity_id))
    return {"unit": {"id": u.pk, "reference_code": u.reference_code, "title": u.title, "dates": u.date_text,
                     "level": u.level.name if u.level_id else "", "reproduction": u.reproduction_conditions},
            "allow_download": allow, **_neighbours(u, public),
            "pages": [{"id": o.pk, "n": i, "filename": o.filename, "kind": kind(o), "mime_type": o.mime_type,
                       "size": o.size} for i, o in enumerate(files, 1)]}


# ── content ──────────────────────────────────────────────────────────────────────────────────────────────────
def _note(u, o, *, actor=None, visitor: str = "") -> None:
    from .models import Consultation
    Consultation.objects.create(entity_id=u.entity_id, unit=u, digital_object=o,
                                channel="portal" if visitor else "staff",
                                user=actor if getattr(actor, "is_authenticated", False) else None,
                                visitor=hashlib.sha256(visitor.encode()).hexdigest()[:16] if visitor else "")
    DigitalObject.objects.filter(pk=o.pk).update(views=o.views + 1)


def image(u: DescriptionUnit, o: DigitalObject, width: int, *, watermark: bool) -> bytes:
    """The page as a JPEG no wider than asked (and than P02), watermarked on the portal when P01 is set."""
    if kind(o) != "image":
        raise ValidationError({"file": "Ce fichier n'est pas une image."})
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    limit = int(conf("max_width", u.entity_id))
    width = max(80, min(int(width or limit), limit))
    try:
        im = Image.open(io.BytesIO(storage.read(o.entity_id, o.provider, o.storage_ref)))
        im.seek(0)
        im = ImageOps.exif_transpose(im)
        im.thumbnail((width, width * 4))
        im = im.convert("RGB")
    except (OSError, Image.DecompressionBombError) as e:
        raise ValidationError({"file": "Image illisible."}) from e
    text = (conf("watermark", u.entity_id) or "").strip() if watermark else ""
    if text and im.width >= 300:
        layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        size = max(14, im.width // 28)
        try:
            font = ImageFont.load_default(size=size)
        except TypeError:
            font = ImageFont.load_default()
        step = size * 6
        for y in range(0, im.height, step):
            for x in range(-(y % (step * 2)), im.width, step * 4):
                d.text((x, y), text[:60], fill=(255, 255, 255, 70), font=font)
        im = Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")
    out = io.BytesIO()
    im.save(out, "JPEG", quality=int(conf("quality", u.entity_id)), optimize=True, progressive=True)
    return out.getvalue()


def staff_file(actor, unit_pk, pk, width: int | None):
    u = staff_unit(actor, unit_pk)
    o = _object(u, pk)
    if width is not None and width <= THUMB:
        return o, image(u, o, width, watermark=False), "image/jpeg"
    _note(u, o, actor=actor)
    if width is not None:
        return o, image(u, o, width, watermark=False), "image/jpeg"
    return o, storage.read(o.entity_id, o.provider, o.storage_ref), o.mime_type or "application/octet-stream"


def public_file(entity_id: int, unit_pk, pk, width: int | None, visitor: str):
    u = public_unit(entity_id, unit_pk)
    o = _object(u, pk)
    if width is not None and width <= THUMB:
        return o, image(u, o, width, watermark=False), "image/jpeg"
    _note(u, o, visitor=visitor or "?")
    if width is not None or kind(o) == "image":
        return o, image(u, o, width or 0, watermark=True), "image/jpeg"
    return o, storage.read(o.entity_id, o.provider, o.storage_ref), o.mime_type or "application/octet-stream"


def stats(actor, entity_id: int, days: int = 30) -> dict:
    ensure_perm(actor, f"{M}.view_digitalobject", entity_id=entity_id)
    from .models import Consultation
    since = timezone.now() - dt.timedelta(days=days)
    qs = Consultation.objects.filter(entity_id=entity_id, at__gte=since)
    top = qs.values("unit_id", "unit__reference_code", "unit__title").annotate(n=Count("id")).order_by("-n")[:15]
    return {"days": days, "total": qs.count(), "portal": qs.filter(channel="portal").count(),
            "visitors": qs.filter(channel="portal").values("visitor").distinct().count(),
            "top": [{"id": t["unit_id"], "reference_code": t["unit__reference_code"], "title": t["unit__title"],
                     "views": t["n"]} for t in top],
            "units": [{"id": u.pk, "reference_code": u.reference_code, "title": u.title[:150],
                       "files": u.n} for u in DescriptionUnit.objects.filter(entity_id=entity_id, archived_at=None)
                      .annotate(n=Count("digital_objects")).filter(n__gt=0).order_by("reference_code")[:200]]}
