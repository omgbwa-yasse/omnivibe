import json

from django.http import JsonResponse
from django.urls import path
from django.utils.dateparse import parse_datetime
from django.views.decorators.csrf import csrf_exempt

from omni.sector import RuleError, module_urls

from . import services as s
from .models import Alert, Tracker

MAX = 500


@csrf_exempt
def positions(request):
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    t = s.by_token(request.headers.get("X-Tracker-Token", ""))
    if t is None:
        return JsonResponse({"message": "Unknown or inactive tracker"}, status=401)
    try:
        body = json.loads(request.body or "{}")
    except ValueError:
        return JsonResponse({"message": "Invalid JSON"}, status=400)
    rows = body.get("positions") if isinstance(body.get("positions"), list) else [body]
    if not rows or len(rows) > MAX:
        return JsonResponse({"message": f"Send between 1 and {MAX} positions"}, status=422)
    done = 0
    try:
        for r in sorted(rows, key=lambda r: str(r.get("at") or "")):
            s.ingest(t, lat=r.get("lat"), lon=r.get("lon"), speed=r.get("speed"),
                     at=parse_datetime(str(r["at"])) if r.get("at") else None)
            done += 1
    except (RuleError, ArithmeticError, TypeError, ValueError) as e:
        return JsonResponse({"message": "Invalid position", "error": str(e), "recorded": done}, status=422)
    return JsonResponse({"recorded": done}, status=201)


urlpatterns = [path("rental_gps/positions", positions)] + module_urls(
    "omni_rental_gps", "rental_gps", [(Tracker, "rotate", s.rotate), (Alert, "handle", s.handle)])
