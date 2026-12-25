from django.core.exceptions import PermissionDenied, ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from modules.payroll.models import PayPeriod
from omni.api import _auth
from omni.core.permissions import PermissionDenied as OmniDenied
from omni.core.permissions import accessible_entities, has_perm

from . import services as s


def periods(request):
    if denied := _auth(request):
        return denied
    try:
        eid = int(request.GET.get("entity") or 0)
    except ValueError:
        return JsonResponse({"message": "Invalid entity"}, status=400)
    if not accessible_entities(request.user).filter(pk=eid).exists() or not has_perm(
        request.user, "accounting.view_accounting", entity_id=eid
    ):
        return JsonResponse({"message": "Forbidden"}, status=403)
    items = s.board(eid)
    if request.GET.get("preview"):
        per = PayPeriod.objects.filter(pk=request.GET["preview"], entity_id=eid).first()
        if per is not None:
            return JsonResponse({"items": items, "preview": s.preview(per)})
    return JsonResponse({"items": items, "can_post": has_perm(request.user, "accounting.post_entries", entity_id=eid)})


@csrf_exempt
def post(request, pk):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    per = PayPeriod.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if per is None:
        return JsonResponse({"message": "Not found"}, status=404)
    try:
        p = s.post(per, actor=request.user)
    except (PermissionDenied, OmniDenied):
        return JsonResponse({"message": "Forbidden"}, status=403)
    except ValidationError as e:
        return JsonResponse({"message": " ".join(e.messages), "errors": e.message_dict}, status=422)
    if p.state == "blocked":
        return JsonResponse({"message": p.error, "errors": {"period": [p.error]}}, status=422)
    return JsonResponse({"state": p.state, "entry_number": p.entry_number})


urlpatterns = [
    path("accounting_payroll/periods", periods),
    path("accounting_payroll/periods/<uuid:pk>/post", post),
]
