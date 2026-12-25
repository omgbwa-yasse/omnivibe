"""API of the add-on treasury_bank_feeds."""
from __future__ import annotations

from django.core.exceptions import ValidationError
from django.urls import path
from rest_framework.response import Response

from addons.connectors.urls import entity_of, guard

from . import services as s

MAX = 20 * 1024 * 1024


@guard(["GET"])
def overview(request):
    return Response(s.overview(request.user, entity_of(request)))


@guard(["POST"])
def link(request, pk):
    s.link(request.user, pk, request.data)
    return Response({"ok": True})


@guard(["POST"])
def unlink(request, pk):
    s.unlink(request.user, pk)
    return Response({"ok": True})


@guard(["POST"])
def fetch(request, pk):
    return Response(s.fetch_now(request.user, pk))


@guard(["POST"])
def camt(request, pk):
    f = request.FILES.get("file")
    if f is None or f.size > MAX:
        raise ValidationError({"file": "Fichier CAMT.053 manquant ou trop gros (20 Mo au plus)."})
    return Response(s.import_camt(request.user, pk, f.read(), f.name))


urlpatterns = [
    path("treasury_bank_feeds/accounts", overview),
    path("treasury_bank_feeds/accounts/<uuid:pk>/link", link),
    path("treasury_bank_feeds/accounts/<uuid:pk>/unlink", unlink),
    path("treasury_bank_feeds/accounts/<uuid:pk>/fetch", fetch),
    path("treasury_bank_feeds/accounts/<uuid:pk>/camt", camt),
]
