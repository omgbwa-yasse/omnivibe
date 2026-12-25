"""API of the add-on aml_sanctions_feed."""
from __future__ import annotations

from django.urls import path
from rest_framework.response import Response

from addons.connectors.urls import entity_of, guard

from . import services as s


@guard(["GET"])
def lists(request):
    return Response(s.overview(request.user, entity_of(request)))


@guard(["POST"])
def update(request):
    done = s.run_update(request.user, entity_of(request))
    errors = [f"{u.code.upper()} : {u.error}" for u in done if u.status == "error"]
    return Response({"updated": [u.code for u in done if u.status == "ok"], "errors": errors,
                     "message": " ".join(errors) or "Listes à jour."}, status=200)


@guard(["GET"])
def screen(request):
    return Response({"items": s.screen(request.user, entity_of(request), request.query_params.get("name", ""))})


urlpatterns = [
    path("aml_sanctions_feed/lists", lists),
    path("aml_sanctions_feed/update", update),
    path("aml_sanctions_feed/screen", screen),
]
