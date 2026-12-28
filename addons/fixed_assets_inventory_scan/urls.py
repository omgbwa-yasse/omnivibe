"""POST fixed_assets_inventory_scan/read {inventory_id, code, location, condition}; GET …/anomalies?inventory=."""
import json

from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.core.permissions import PermissionDenied, accessible_entities
from omni.sector import module_urls, serialize

from . import services as s


def _inventory(request, pk):
    from modules.fixed_assets.models import Inventory
    return Inventory.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()


@csrf_exempt
def read(request):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    try:
        body = json.loads(request.body or "{}")
    except ValueError:
        return JsonResponse({"message": "Invalid JSON"}, status=400)
    inv = _inventory(request, body.get("inventory_id"))
    if inv is None:
        return JsonResponse({"message": "Not found"}, status=404)
    try:
        scan = s.read(actor=request.user, inventory=inv, code=str(body.get("code") or ""),
                      location=str(body.get("location") or ""), condition=str(body.get("condition") or "good"))
    except PermissionDenied:
        return JsonResponse({"message": "Forbidden"}, status=403)
    except ValidationError as e:
        return JsonResponse({"message": "Invalid", "errors": e.message_dict}, status=422)
    return JsonResponse(serialize(scan), status=201)


def anomalies(request):
    if denied := _auth(request):
        return denied
    inv = _inventory(request, request.GET.get("inventory"))
    if inv is None:
        return JsonResponse({"message": "Not found"}, status=404)
    return JsonResponse(s.anomalies(inv))


urlpatterns = [path("fixed_assets_inventory_scan/read", read),
               path("fixed_assets_inventory_scan/anomalies", anomalies)] + module_urls(
    "omni_fixed_assets_inventory_scan", "fixed_assets_inventory_scan", [])
