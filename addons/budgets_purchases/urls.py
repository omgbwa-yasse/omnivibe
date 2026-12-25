from django.http import JsonResponse
from django.urls import path

from modules.purchases.models import PurchaseOrder
from omni.api import _auth
from omni.core.permissions import accessible_entities, has_perm

from . import services as s

VIEW = "budgets.view_budgets"


def commitments(request):
    if denied := _auth(request):
        return denied
    try:
        eid = int(request.GET.get("entity") or 0)
    except ValueError:
        return JsonResponse({"message": "Invalid entity"}, status=400)
    if not accessible_entities(request.user).filter(pk=eid).exists() or not has_perm(request.user, VIEW, entity_id=eid):
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse({"items": s.rows(eid)})


def check(request, pk):
    if denied := _auth(request):
        return denied
    po = PurchaseOrder.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if po is None:
        return JsonResponse({"message": "Not found"}, status=404)
    if not has_perm(request.user, VIEW, entity_id=po.entity_id):
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse(
        {
            "lines": s.check(po),
            "committed": [{"amount": str(c.amount), "state": c.state, "line": c.line.code} for c in s.commitments(po)],
        }
    )


urlpatterns = [
    path("budgets_purchases/commitments", commitments),
    path("budgets_purchases/orders/<str:pk>/check", check),
]
