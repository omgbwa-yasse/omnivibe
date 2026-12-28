"""POST maintenance_iot/readings — header `X-Sensor-Token`, body {value, read_at?} or {readings: [{value, read_at}]}."""
import json

from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.urls import path
from django.utils.dateparse import parse_datetime
from django.views.decorators.csrf import csrf_exempt

from omni.core.permissions import PermissionDenied
from omni.sector import module_urls

from . import services as s
from .models import Sensor

MAX = 200


@csrf_exempt
def readings(request):
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    sensor = s.by_token(request.headers.get("X-Sensor-Token", ""))
    if sensor is None:
        return JsonResponse({"message": "Unknown or inactive sensor"}, status=401)
    try:
        body = json.loads(request.body or "{}")
    except ValueError:
        return JsonResponse({"message": "Invalid JSON"}, status=400)
    rows = body.get("readings") if isinstance(body.get("readings"), list) else [body]
    if not rows or len(rows) > MAX:
        return JsonResponse({"message": f"Send between 1 and {MAX} readings"}, status=422)
    done = 0
    try:
        for r in rows:
            at = parse_datetime(str(r.get("read_at"))) if r.get("read_at") else None
            s.ingest(sensor, r.get("value"), read_at=at)
            done += 1
    except PermissionDenied:
        return JsonResponse({"message": "The owner of the sensor may not record readings", "recorded": done},
                            status=403)
    except (ValidationError, ArithmeticError, TypeError, ValueError) as e:
        msg = getattr(e, "message_dict", None) or str(e)
        return JsonResponse({"message": "Invalid reading", "errors": msg, "recorded": done}, status=422)
    return JsonResponse({"recorded": done}, status=201)


urlpatterns = [path("maintenance_iot/readings", readings)] + module_urls(
    "omni_maintenance_iot", "maintenance_iot", [(Sensor, "rotate", s.rotate)])
