import json

from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.core.permissions import has_perm
from omni.sector import RuleError, module_urls

from . import services as s
from .models import Invitation


@csrf_exempt
def scan_view(request):
    if request.method != "POST":
        return JsonResponse({"detail": "POST"}, status=405)
    from omni.api import _auth
    if denied := _auth(request):
        return denied
    body = json.loads(request.body or b"{}")
    entity_id = int(body.get("entity") or 0)
    if not has_perm(request.user, "visitors.manage", entity_id=entity_id):
        return JsonResponse({"detail": "forbidden"}, status=403)
    try:
        inv = s.arrive_by_code(entity_id, str(body.get("token", "")), actor=request.user)
    except RuleError as e:
        return JsonResponse({"detail": str(e)}, status=422)
    return JsonResponse({"invitation": inv.pk, "visit": str(inv.visit_id), "visitor": inv.name})


urlpatterns = [path("visitors_preregistration/scan", scan_view)] + module_urls(
    "omni_visitors_preregistration", "visitors_preregistration",
    [(Invitation, "arrive", s.arrive), (Invitation, "cancel", s.cancel)])
