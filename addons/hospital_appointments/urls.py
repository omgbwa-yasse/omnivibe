import datetime as dt

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import JsonResponse
from django.urls import path
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from modules.appointments.models import Appointment
from omni.api import _auth
from omni.core.permissions import PermissionDenied as OmniDenied
from omni.core.permissions import accessible_entities, has_perm

from . import services as s


def _err(e: Exception) -> JsonResponse:
    if isinstance(e, (PermissionDenied, OmniDenied)):
        return JsonResponse({"message": "Forbidden"}, status=403)
    errors = getattr(e, "message_dict", None) or {"__all__": list(getattr(e, "messages", [str(e)]))}
    return JsonResponse({"message": " ".join(m for v in errors.values() for m in v), "errors": errors}, status=422)


def day(request):
    if denied := _auth(request):
        return denied
    try:
        eid = int(request.GET.get("entity") or 0)
        on = dt.date.fromisoformat(request.GET["date"]) if request.GET.get("date") else timezone.localdate()
    except ValueError:
        return JsonResponse({"message": "Invalid parameters"}, status=400)
    if not accessible_entities(request.user).filter(pk=eid).exists() or not has_perm(
        request.user, "hospital.view_encounter", entity_id=eid
    ):
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse(
        {
            "date": on.isoformat(),
            "items": s.day(eid, on),
            "can_check_in": has_perm(request.user, "hospital.add_encounter", entity_id=eid),
        }
    )


@csrf_exempt
def check_in(request, pk):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    a = Appointment.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if a is None:
        return JsonResponse({"message": "Not found"}, status=404)
    try:
        v = s.check_in(actor=request.user, appointment=a)
    except (ValidationError, PermissionDenied, OmniDenied) as e:
        return _err(e)
    return JsonResponse({"encounter": {"id": str(v.encounter.pk), "number": v.encounter.number}})


urlpatterns = [
    path("hospital_appointments/day", day),
    path("hospital_appointments/appointments/<str:pk>/check_in", check_in),
]
