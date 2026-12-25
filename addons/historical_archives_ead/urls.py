"""API of the add-on historical_archives_ead."""
from __future__ import annotations

import hashlib

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse
from django.urls import path
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from rest_framework.response import Response

from addons.connectors.urls import entity_of, guard

from . import oai
from . import services as s
from .models import Harvest

RATE = 120   # OAI requests a minute per address


def _xml(data: bytes, name: str) -> HttpResponse:
    r = HttpResponse(data, content_type="application/xml; charset=utf-8")
    r["Content-Disposition"] = f'attachment; filename="{name}"'
    return r


def _upload(request) -> tuple[bytes, str]:
    f = request.FILES.get("file")
    if f is not None:
        return f.read(s.MAX_BYTES + 1), f.name
    xml = (request.data or {}).get("xml") or ""
    return xml.encode() if isinstance(xml, str) else b"", ""


def _flag(request, key: str) -> bool:
    return str((request.data or {}).get(key, "")).lower() in ("1", "true", "on", "yes")


@guard(["GET"])
def overview(request):
    return Response(s.overview(request.user, entity_of(request)))


@guard(["POST"])
def import_ead(request):
    data, name = _upload(request)
    parent = (request.data or {}).get("parent")
    return Response(s.import_ead(request.user, entity_of(request), data, filename=name,
                                 dry_run=_flag(request, "dry_run"),
                                 parent_id=int(parent) if str(parent or "").isdigit() else None))


@guard(["POST"])
def import_eac(request):
    data, name = _upload(request)
    return Response(s.import_eac(request.user, entity_of(request), data, filename=name,
                                 dry_run=_flag(request, "dry_run")))


@guard(["GET"])
def export_ead(request, pk):
    return _xml(*s.export_ead(request.user, pk))


@guard(["GET"])
def export_eac(request, pk):
    return _xml(*s.export_eac(request.user, pk))


@csrf_exempt
def oai_view(request, entity):
    """The public OAI-PMH endpoint (GET or POST form), open only when P01 is on."""
    if not oai.open_repository(entity):
        return HttpResponse("Entrepôt OAI-PMH fermé.", status=404, content_type="text/plain; charset=utf-8")
    ip = (request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip()
          or request.META.get("REMOTE_ADDR", "")) or "?"
    key = f"oai:{entity}:{ip}:{timezone.now():%Y%m%d%H%M}"
    hits = cache.get_or_set(key, 0, 70)
    if hits >= RATE:
        r = HttpResponse("Trop de requêtes.", status=503, content_type="text/plain; charset=utf-8")
        r["Retry-After"] = "60"
        return r
    cache.set(key, hits + 1, 70)
    params = {k: v for k, v in (request.POST if request.method == "POST" else request.GET).items()}
    oai.backfill(entity)
    portal = getattr(settings, "OMNI_FRONTEND_URL", "").rstrip("/")
    xml, note = oai.handle(entity, params, base_url=request.build_absolute_uri(request.path),
                           portal_url=f"{portal}/portal/{entity}" if portal else "")
    Harvest.objects.create(entity_id=entity, visitor=hashlib.sha256(ip.encode()).hexdigest()[:16], **note)
    return HttpResponse(xml, content_type="text/xml; charset=utf-8")


urlpatterns = [
    path("historical_archives_ead/overview", overview),
    path("historical_archives_ead/import/ead", import_ead),
    path("historical_archives_ead/import/eac", import_eac),
    path("historical_archives_ead/units/<int:pk>/ead", export_ead),
    path("historical_archives_ead/creators/<int:pk>/eac", export_eac),
    path("historical_archives_ead/oai/<int:entity>", oai_view),
]
