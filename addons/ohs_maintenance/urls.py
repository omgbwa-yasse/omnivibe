import json

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.core.permissions import accessible_entities, has_perm

from . import services as s


def _eid(request) -> int | None:
    allowed = list(accessible_entities(request.user).values_list("pk", flat=True))
    eid = int(request.GET.get("entity") or 0) or (allowed[0] if allowed else 0)
    return eid if eid in allowed else None


def hazards(request):
    if denied := _auth(request):
        return denied
    eid = _eid(request)
    if eid is None or not has_perm(request.user, "ohs.view", entity_id=eid):
        return JsonResponse({"message": "Action non autorisée."}, status=403)
    from modules.maintenance.models import Equipment

    return JsonResponse(
        {
            "data": s.rows(eid),
            "equipment": [
                {"id": str(e.pk), "label": f"{e.code} {e.name}"}
                for e in Equipment.objects.filter(entity_id=eid).exclude(status="scrapped").order_by("code")
            ],
        }
    )


@csrf_exempt
def work_order(request, pk):
    if denied := _auth(request):
        return denied
    from modules.ohs.models import Hazard

    h = Hazard.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if h is None:
        return JsonResponse({"message": "Introuvable."}, status=404)
    d = json.loads(request.body or b"{}")
    try:
        out = s.order_for_hazard(
            actor=request.user, hazard=h, equipment_id=d.get("equipment_id"), priority=d.get("priority") or "high"
        )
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
    return JsonResponse(out, status=201)


urlpatterns = [
    path("ohs_maintenance/hazards", hazards),
    path("ohs_maintenance/hazards/<uuid:pk>/work-order", work_order),
]
