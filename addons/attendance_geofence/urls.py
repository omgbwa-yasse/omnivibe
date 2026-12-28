"""POST attendance_geofence/punch {latitude, longitude, accuracy_m, direction} — own punch from a phone."""
import json

from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.core.permissions import PermissionDenied
from omni.sector import module_urls

from . import services as s


@csrf_exempt
def punch(request):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    from modules.hr.models import Employee
    employee = Employee.objects.filter(user=request.user).exclude(status__in=("draft", "left")).first()
    if employee is None:
        return JsonResponse({"message": "No employee record is linked to your account."}, status=404)
    try:
        body = json.loads(request.body or "{}")
        att = s.geo_punch(actor=request.user, employee=employee, latitude=body.get("latitude"),
                          longitude=body.get("longitude"), accuracy_m=body.get("accuracy_m") or 0,
                          direction=str(body.get("direction") or ""))
    except (ValueError, TypeError, ArithmeticError):
        return JsonResponse({"message": "Send latitude and longitude."}, status=400)
    except (PermissionDenied,) as e:
        return JsonResponse({"message": str(e)}, status=403)
    except ValidationError as e:
        return JsonResponse({"message": "Invalid", "errors": e.message_dict if hasattr(e, "error_dict")
                             else {"__all__": e.messages}}, status=422)
    return JsonResponse({"result": att.result, "zone": att.zone.name if att.zone else None,
                         "distance_m": att.distance_m, "punch_id": str(att.punch_id or "") or None},
                        status=201 if att.result == "accepted" else 200)


urlpatterns = [path("attendance_geofence/punch", punch)] + module_urls("omni_attendance_geofence",
                                                                         "attendance_geofence")
