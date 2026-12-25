import json

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.core.permissions import accessible_entities, has_perm

from . import services as s
from .models import Link


@csrf_exempt
def asset(request, pk):
    if denied := _auth(request):
        return denied
    from modules.fixed_assets.models import Asset

    a = Asset.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if a is None or not has_perm(request.user, "fixed_assets.view_assets", entity_id=a.entity_id):
        return JsonResponse({"message": "Introuvable."}, status=404)
    if request.method == "POST":
        if not has_perm(request.user, "fixed_assets.manage", entity_id=a.entity_id):
            return JsonResponse({"message": "Action non autorisée."}, status=403)
        d = json.loads(request.body or b"{}")
        from modules.maintenance.models import Equipment

        eq = (
            Equipment.objects.filter(pk=d["equipment_id"], entity_id=a.entity_id).first()
            if d.get("equipment_id")
            else None
        )
        try:
            s.link(actor=request.user, asset=a, equipment=eq)
        except ValidationError as e:
            return JsonResponse(
                {
                    "message": "Corrigez les champs signalés.",
                    "errors": e.message_dict if hasattr(e, "error_dict") else {"__all__": e.messages},
                },
                status=422,
            )
        except PermissionDenied:
            return JsonResponse({"message": "Action non autorisée."}, status=403)
    lk = Link.objects.select_related("equipment").filter(asset=a).first()
    return JsonResponse({"linked": lk is not None, **(s.summary(lk) if lk else {})})


urlpatterns = [path("fixed_assets_maintenance/assets/<uuid:pk>", asset)]
