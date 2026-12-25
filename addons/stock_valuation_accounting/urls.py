import json

from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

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


def postings(request):
    if denied := _auth(request):
        return denied
    if (eid := _eid(request, "accounting.view_accounting", request.GET.get("entity"))) is None:
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse(
        {**s.summary(eid), "can_retry": has_perm(request.user, "accounting.post_entries", entity_id=eid)}
    )


@csrf_exempt
def retry(request):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    try:
        body = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return JsonResponse({"message": "Invalid JSON"}, status=400)
    if (eid := _eid(request, "accounting.post_entries", body.get("entity"))) is None:
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse({"posted": s.retry(eid)})


urlpatterns = [
    path("stock_valuation_accounting/postings", postings),
    path("stock_valuation_accounting/retry", retry),
]
