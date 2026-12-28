from django.http import JsonResponse
from django.urls import path
from django.utils.dateparse import parse_datetime

from omni.core.activation import is_enabled
from omni.sector import module_urls

from . import services as s


def offer_view(request, entity_id: int):
    """Public: what can be rented on these dates, and the price (for the company's website)."""
    if not is_enabled("rental_online", entity_id):
        return JsonResponse({"detail": "not found"}, status=404)
    start, end = parse_datetime(request.GET.get("start", "")), parse_datetime(request.GET.get("end", ""))
    if not start or not end:
        return JsonResponse({"detail": "start and end expected (ISO 8601)"}, status=400)
    r = JsonResponse({"results": s.offer(entity_id, start, end, request.GET.get("branch") or None)})
    r["Access-Control-Allow-Origin"] = "*"
    return r


urlpatterns = [path("rental_online/<int:entity_id>/offer", offer_view)] + module_urls(
    "omni_rental_online", "rental_online", [])
