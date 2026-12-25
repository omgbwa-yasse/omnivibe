"""API of the add-on travel_gds."""
from __future__ import annotations

from django.urls import path
from rest_framework.response import Response

from addons.connectors.urls import entity_of, guard

from . import services as s


@guard(["GET"])
def overview(request):
    return Response(s.overview(request.user, entity_of(request), request.query_params.get("file")))


@guard(["POST"])
def search(request):
    x = s.search(request.user, entity_of(request), request.data)
    return Response({"id": x.pk, "offers": len(x.offers)})


@guard(["POST"])
def book(request):
    o = s.book(request.user, entity_of(request), request.data)
    return Response({"pnr": o.pnr})


@guard(["POST"])
def cancel(request, pk):
    s.cancel(request.user, entity_of(request), pk)
    return Response({"ok": True})


urlpatterns = [
    path("travel_gds/overview", overview),
    path("travel_gds/search", search),
    path("travel_gds/book", book),
    path("travel_gds/orders/<int:pk>/cancel", cancel),
]
