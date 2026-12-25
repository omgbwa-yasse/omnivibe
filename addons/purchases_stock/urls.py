"""API of purchases_stock: the restocking proposal and the creation of the draft orders."""
from __future__ import annotations

import json

from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.core.models import Entity
from omni.core.permissions import accessible_entities, has_perm
from omni.sector import RuleError

from . import services as s


def _entity(request, perm: str, eid=None):
    from omni.api import _auth

    if denied := _auth(request):
        return None, denied
    try:
        eid = int(eid or request.GET.get("entity") or 0)
    except (TypeError, ValueError):
        eid = 0
    if not accessible_entities(request.user).filter(pk=eid).exists() or not has_perm(request.user, perm, entity_id=eid):
        return None, JsonResponse({"message": "Forbidden"}, status=403)
    return Entity.objects.get(pk=eid), None


def proposal(request):
    entity, denied = _entity(request, "purchases.view")
    return denied or JsonResponse(s.proposal(entity))


@csrf_exempt
def orders(request):
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    try:
        data = json.loads(request.body or b"{}")
    except ValueError:
        return JsonResponse({"message": "Invalid JSON"}, status=400)
    entity, denied = _entity(request, "purchases.manage", data.get("entity"))
    if denied:
        return denied
    ids = {str(i) for i in data.get("product_ids") or []} or None
    try:
        pos = s.create_orders(entity, actor=request.user, product_ids=ids)
    except RuleError as e:
        return JsonResponse({"message": str(e)}, status=422)
    return JsonResponse({"orders": [{"id": po.pk, "supplier": po.supplier.name, "lines": po.lines.count(),
                                     "total": str(po.total)} for po in pos]})


urlpatterns = [path("purchases_stock/proposal", proposal), path("purchases_stock/orders", orders)]
