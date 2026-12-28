"""POST shifts_marketplace/offer {shift_id, note} — the employee offers his own shift (or a planner any shift)."""
import json

from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.core.permissions import accessible_entities, has_perm
from omni.sector import module_urls, serialize

from . import services as s
from .models import Offer


@csrf_exempt
def offer(request):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    from modules.shifts.models import Shift
    try:
        body = json.loads(request.body or "{}")
    except ValueError:
        return JsonResponse({"message": "Invalid JSON"}, status=400)
    shift = Shift.objects.filter(pk=body.get("shift_id"), entity__in=accessible_entities(request.user)) \
        .select_related("employee", "roster").first()
    if shift is None:
        return JsonResponse({"message": "Not found"}, status=404)
    own = shift.employee.user_id == request.user.pk
    if not own and not has_perm(request.user, "shifts_marketplace.manage", entity_id=shift.entity_id):
        return JsonResponse({"message": "Forbidden"}, status=403)
    try:
        o = s.offer(actor=request.user, shift=shift, note=str(body.get("note") or ""))
    except ValidationError as e:
        return JsonResponse({"message": "Invalid", "errors": e.message_dict}, status=422)
    return JsonResponse(serialize(o), status=201)


urlpatterns = [path("shifts_marketplace/offer", offer)] + module_urls(
    "omni_shifts_marketplace", "shifts_marketplace",
    [(Offer, "claim", s.claim), (Offer, "approve", s.approve), (Offer, "refuse", s.refuse),
     (Offer, "withdraw", s.withdraw)])
