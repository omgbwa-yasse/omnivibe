import json

from django.core.exceptions import ValidationError
from django.core.serializers.json import DjangoJSONEncoder
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.core.permissions import PermissionDenied, accessible_entities

from . import services as s
from .models import Link


@csrf_exempt
def links(request, pk):
    from modules.dashboards.models import Dashboard

    if denied := _auth(request):
        return denied
    d = Dashboard.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if d is None or not s._can(request.user, d):
        return JsonResponse({"message": "Introuvable."}, status=404)
    if request.method == "POST":
        body = json.loads(request.body or b"{}")
        try:
            link, token = s.create(
                user=request.user, dashboard=d, days=int(body.get("days") or 7), label=str(body.get("label") or "")
            )
        except PermissionDenied:
            return JsonResponse({"message": "Action non autorisée."}, status=403)
        except ValidationError as e:
            return JsonResponse({"message": "Corrigez les champs signalés.", "errors": e.message_dict}, status=422)
        return JsonResponse({**s.row(link), "token": token}, status=201)
    return JsonResponse({"data": [s.row(x) for x in Link.objects.filter(dashboard=d)]})


@csrf_exempt
def link(request, pk: int):
    if denied := _auth(request):
        return denied
    x = Link.objects.select_related("dashboard").filter(pk=pk).first()
    if x is None or not s._can(request.user, x.dashboard):
        return JsonResponse({"message": "Introuvable."}, status=404)
    s.revoke(user=request.user, link=x)
    return JsonResponse(s.row(x))


def public(request, token: str):
    x = s.resolve(token)
    if x is None:
        return JsonResponse({"message": "Lien expiré ou révoqué."}, status=404)
    return JsonResponse(s.public(x), encoder=DjangoJSONEncoder)


urlpatterns = [
    path("dashboards_share/dashboards/<uuid:pk>/links", links),
    path("dashboards_share/links/<int:pk>", link),
    path("dashboards_share/public/<str:token>", public),
]
