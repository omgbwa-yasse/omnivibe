"""API of the add-on historical_archives_viewer."""
from __future__ import annotations

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.http import HttpResponse, JsonResponse
from django.urls import path
from django.utils import timezone
from rest_framework.response import Response

from addons.connectors.urls import entity_of, guard

from . import services as s

RATE = 600   # pages a minute per address on the portal


def _width(request) -> int | None:
    w = request.GET.get("w")
    return int(w) if w and w.isdigit() else None


def _file(o, data: bytes, ctype: str, download: bool) -> HttpResponse:
    r = HttpResponse(data, content_type=ctype)
    name = o.filename if ctype == (o.mime_type or "") else o.filename.rsplit(".", 1)[0] + ".jpg"
    r["Content-Disposition"] = f'{"attachment" if download else "inline"}; filename="{name}"'
    r["X-Content-Type-Options"] = "nosniff"
    r["Cache-Control"] = "private, max-age=300"
    return r


@guard(["GET"])
def pages(request, pk):
    return Response(s.pages(s.staff_unit(request.user, pk), public=False))


@guard(["GET"])
def stats(request):
    return Response(s.stats(request.user, entity_of(request)))


@guard(["GET"])
def staff_file(request, unit, pk):
    o, data, ctype = s.staff_file(request.user, unit, pk, _width(request))
    return _file(o, data, ctype, False)


def _public(fn):
    def view(request, entity, *a, **kw):
        ip = (request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip()
              or request.META.get("REMOTE_ADDR", "")) or "?"
        key = f"hav:{entity}:{ip}:{timezone.now():%Y%m%d%H%M}"
        hits = cache.get_or_set(key, 0, 70)
        if hits >= RATE:
            return JsonResponse({"message": "Trop de requêtes."}, status=429)
        cache.set(key, hits + 1, 70)
        try:
            return fn(request, entity, ip, *a, **kw)
        except ValidationError:
            return JsonResponse({"message": "Introuvable."}, status=404)
    view.__name__ = fn.__name__
    return view


@_public
def public_pages(request, entity, ip, pk):
    return JsonResponse(s.pages(s.public_unit(entity, pk), public=True))


@_public
def public_file(request, entity, ip, unit, pk):
    o, data, ctype = s.public_file(entity, unit, pk, _width(request), ip)
    return _file(o, data, ctype, False)


urlpatterns = [
    path("historical_archives_viewer/stats", stats),
    path("historical_archives_viewer/units/<int:pk>", pages),
    path("historical_archives_viewer/units/<int:unit>/files/<int:pk>", staff_file),
    path("historical_archives_viewer/public/<int:entity>/units/<int:pk>", public_pages),
    path("historical_archives_viewer/public/<int:entity>/units/<int:unit>/files/<int:pk>", public_file),
]
