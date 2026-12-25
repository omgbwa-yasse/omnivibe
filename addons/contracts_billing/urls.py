import json

from django.http import JsonResponse
from django.urls import path
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from modules.contracts.models import Contract
from omni.api import _auth
from omni.core.permissions import accessible_entities, has_perm

from . import services as s


def _eid(request, perm: str, raw) -> int | None:
    try:
        eid = int(raw or 0)
    except (TypeError, ValueError):
        return None
    if not accessible_entities(request.user).filter(pk=eid).exists() or not has_perm(request.user, perm, entity_id=eid):
        return None
    return eid


def installments(request):
    if denied := _auth(request):
        return denied
    if (eid := _eid(request, "contracts.view", request.GET.get("entity"))) is None:
        return JsonResponse({"message": "Forbidden"}, status=403)
    items = s.rows(eid, state=request.GET.get("state", ""))
    today = timezone.localdate().isoformat()
    return JsonResponse(
        {
            "items": items,
            "due": sum(1 for i in items if i["state"] == "planned" and i["due_on"] <= today),
            "can_run": has_perm(request.user, "contracts.operate", entity_id=eid),
        }
    )


@csrf_exempt
def run(request):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    try:
        body = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return JsonResponse({"message": "Invalid JSON"}, status=400)
    if (eid := _eid(request, "contracts.operate", body.get("entity"))) is None:
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse({"invoiced": s.run(eid, actor=request.user)})


@csrf_exempt
def reschedule(request, pk):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    c = Contract.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if c is None:
        return JsonResponse({"message": "Not found"}, status=404)
    if not has_perm(request.user, "contracts.operate", entity_id=c.entity_id):
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse({"planned": len(s.schedule(c))})


urlpatterns = [
    path("contracts_billing/installments", installments),
    path("contracts_billing/run", run),
    path("contracts_billing/contracts/<str:pk>/schedule", reschedule),
]
