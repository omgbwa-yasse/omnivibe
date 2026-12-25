"""API of the add-on recruitment_job_boards: screen (authenticated) and public careers page."""
from __future__ import annotations

from django.core.cache import cache
from django.http import HttpResponse, JsonResponse
from django.urls import path
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from rest_framework.response import Response

from addons.connectors.urls import entity_of, guard

from . import services as s

RATE = 10    # applications a minute per address


@guard(["GET"])
def overview(request):
    return Response(s.overview(request.user, entity_of(request)))


@guard(["POST"])
def board(request):
    return Response({"id": s.save_board(request.user, entity_of(request), request.data).pk})


@guard(["POST"])
def simulate(request, pk):
    x = s.simulate(request.user, entity_of(request), pk)
    return Response({"application": x.application_id})


def _error(e) -> str:
    msg = getattr(e, "message_dict", None)
    return " ".join(m for v in msg.values() for m in v) if msg else "Refusé."


def _public(fn):
    def view(request, *a, **kw):
        try:
            return JsonResponse(fn(request, *a, **kw))
        except Exception as e:
            if not hasattr(e, "message_dict"):
                return JsonResponse({"message": "Offre close."}, status=400)
            text = _error(e)
            return JsonResponse({"message": text, "errors": e.message_dict},
                                status=404 if "introuvable" in text or "indisponible" in text else 400)
    view.__name__ = fn.__name__
    return csrf_exempt(view)


@_public
def careers(request, entity):
    return s.careers(entity)


@_public
def job(request, entity, number):
    if request.method == "GET":
        return s.job(entity, number)
    ip = request.META.get("REMOTE_ADDR", "")
    key = f"rjb:{ip}:{timezone.now():%Y%m%d%H%M}"
    hits = cache.get_or_set(key, 0, 70)
    if hits >= RATE:
        raise s.ValidationError({"form": "Trop de candidatures, réessayez dans une minute."})
    cache.set(key, hits + 1, 70)
    x = s.apply(entity, number, request.POST, request.FILES.get("cv"))
    return {"ok": True, "reference": f"{x.opening_number}-{x.pk}"}


def feed(request, token):
    try:
        body = s.feed(token)
    except Exception as e:
        return JsonResponse({"message": _error(e)}, status=404)
    return HttpResponse(body, content_type="application/xml; charset=utf-8")


urlpatterns = [
    path("recruitment_job_boards/overview", overview),
    path("recruitment_job_boards/boards", board),
    path("recruitment_job_boards/boards/<int:pk>/simulate", simulate),
    path("recruitment_job_boards/feed/<str:token>.xml", feed),
    path("recruitment_job_boards/public/<int:entity>", careers),
    path("recruitment_job_boards/public/<int:entity>/<str:number>", job),
]
