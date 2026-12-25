"""API of sales_stock: availability of a document, the issues (failed first) and their retry."""
from __future__ import annotations

from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from modules.sales.models import SalesDocument
from omni.core.permissions import accessible_entities, has_perm

from . import services as s
from .models import StockIssue


def _auth(request):
    from omni.api import _auth as auth

    return auth(request)


def availability(request, pk: int):
    if denied := _auth(request):
        return denied
    doc = SalesDocument.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if doc is None:
        return JsonResponse({"message": "Not found"}, status=404)
    if not has_perm(request.user, "sales.view", entity_id=doc.entity_id):
        return JsonResponse({"message": "Forbidden"}, status=403)
    rows = s.availability(doc)
    return JsonResponse({"lines": rows, "short": sum(1 for r in rows if r["short"])})


def _row(r: StockIssue) -> dict:
    d = r.document
    return {"id": r.pk, "document_id": d.pk, "number": d.number, "customer": str(d.customer or ""),
            "date": d.date.isoformat(), "kind": r.kind, "state": r.state, "moves": r.moves, "error": r.error,
            "attempts": r.attempts, "updated_at": r.updated_at.isoformat()}


def issues(request):
    if denied := _auth(request):
        return denied
    try:
        eid = int(request.GET.get("entity") or 0)
    except ValueError:
        eid = 0
    if not accessible_entities(request.user).filter(pk=eid).exists() or not has_perm(request.user, "stock.view",
                                                                                      entity_id=eid):
        return JsonResponse({"message": "Forbidden"}, status=403)
    qs = StockIssue.objects.filter(entity_id=eid).select_related("document", "document__customer")
    if request.GET.get("state"):
        qs = qs.filter(state=request.GET["state"])
    rows = sorted(qs[:200], key=lambda r: (r.state != "failed", -r.updated_at.timestamp()))
    return JsonResponse({"items": [_row(r) for r in rows],
                         "failed": StockIssue.objects.filter(entity_id=eid, state="failed").count()})


@csrf_exempt
def retry(request, pk: int):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    row = StockIssue.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).select_related(
        "document").first()
    if row is None:
        return JsonResponse({"message": "Not found"}, status=404)
    if not has_perm(request.user, "stock.operate", entity_id=row.entity_id):
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse(_row(s.issue(row.document)))


urlpatterns = [
    path("sales_stock/documents/<int:pk>/availability", availability),
    path("sales_stock/issues", issues),
    path("sales_stock/issues/<int:pk>/retry", csrf_exempt(retry)),
]
