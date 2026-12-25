"""API of accounting_sales_purchases: the postings (failed first) and their retry."""
from __future__ import annotations

from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.core.permissions import accessible_entities, has_perm

from . import services as s
from .models import Posting


def _auth(request):
    from omni.api import _auth as auth

    return auth(request)


def _row(p: Posting) -> dict:
    return {"id": p.pk, "source": p.source, "kind": p.kind, "kind_label": str(p.get_kind_display()),
            "label": p.label, "amount": str(p.amount), "state": p.state, "error": p.error, "attempts": p.attempts,
            "entry_id": p.entry_id, "entry_number": getattr(p.entry, "number", "") if p.entry_id else "",
            "updated_at": p.updated_at.isoformat()}


def postings(request):
    if denied := _auth(request):
        return denied
    try:
        eid = int(request.GET.get("entity") or 0)
    except ValueError:
        eid = 0
    if not accessible_entities(request.user).filter(pk=eid).exists() or not has_perm(
            request.user, "accounting.view_accounting", entity_id=eid):
        return JsonResponse({"message": "Forbidden"}, status=403)
    qs = Posting.objects.filter(entity_id=eid).select_related("entry")
    rows = sorted(qs[:300], key=lambda p: (p.state != "failed", -p.updated_at.timestamp()))
    return JsonResponse({"items": [_row(p) for p in rows], "failed": qs.filter(state="failed").count(),
                         "done": qs.filter(state="done").count()})


@csrf_exempt
def retry(request, pk: int):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    row = Posting.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if row is None:
        return JsonResponse({"message": "Not found"}, status=404)
    if not has_perm(request.user, "accounting.post_entries", entity_id=row.entity_id):
        return JsonResponse({"message": "Forbidden"}, status=403)
    s.retry_failed(row.entity_id)
    return JsonResponse({"failed": Posting.objects.filter(entity_id=row.entity_id, state="failed").count()})


urlpatterns = [path("accounting_sales_purchases/postings", postings),
               path("accounting_sales_purchases/postings/<int:pk>/retry", retry)]
