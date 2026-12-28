"""POST helpdesk_discovery/report — header `X-Agent-Token`, body {machines: [{hostname, serial_number, mac, ip,
manufacturer, model_ref, os, software: [{name, version}]}]}."""
import json

from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.core.permissions import PermissionDenied
from omni.sector import module_urls

from . import services as s
from .models import Agent


@csrf_exempt
def report(request):
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    agent = s.by_token(request.headers.get("X-Agent-Token", ""))
    if agent is None:
        return JsonResponse({"message": "Unknown or inactive agent"}, status=401)
    try:
        body = json.loads(request.body or "{}")
    except ValueError:
        return JsonResponse({"message": "Invalid JSON"}, status=400)
    machines = body.get("machines")
    if not isinstance(machines, list) or not 1 <= len(machines) <= s.MAX:
        return JsonResponse({"message": f"Send between 1 and {s.MAX} machines"}, status=422)
    try:
        found = s.report(agent, machines)
    except PermissionDenied:
        return JsonResponse({"message": "The owner of the agent may not manage assets"}, status=403)
    except ValidationError as e:
        return JsonResponse({"message": "Invalid", "errors": getattr(e, "message_dict", str(e))}, status=422)
    return JsonResponse({"received": len(found), "results": [d.result for d in found]}, status=201)


urlpatterns = [path("helpdesk_discovery/report", report)] + module_urls(
    "omni_helpdesk_discovery", "helpdesk_discovery", [(Agent, "rotate", s.rotate)])
