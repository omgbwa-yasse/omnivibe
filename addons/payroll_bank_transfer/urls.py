"""API of payroll_bank_transfer: closed periods with their batches, preparation, lines, file, execution."""
from __future__ import annotations

import datetime as dt
import json

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import HttpResponse, JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from modules.payroll.models import PayPeriod
from modules.treasury.models import CashAccount
from omni.core.permissions import PermissionDenied as OmniDenied
from omni.core.permissions import accessible_entities, has_perm

from . import services as s
from .models import TransferBatch


def _auth(request):
    from omni.api import _auth as auth

    return auth(request)


def _err(e: Exception) -> JsonResponse:
    if isinstance(e, (PermissionDenied, OmniDenied)):
        return JsonResponse({"message": "Forbidden"}, status=403)
    errors = e.message_dict if hasattr(e, "error_dict") else {"__all__": e.messages}
    return JsonResponse({"message": " ".join(m for v in errors.values() for m in v), "errors": errors}, status=422)


def periods(request):
    if denied := _auth(request):
        return denied
    try:
        eid = int(request.GET.get("entity") or 0)
    except ValueError:
        eid = 0
    if not accessible_entities(request.user).filter(pk=eid).exists() or not has_perm(request.user, s.PERM,
                                                                                      entity_id=eid):
        return JsonResponse({"message": "Forbidden"}, status=403)
    rows = PayPeriod.objects.filter(entity_id=eid, status=PayPeriod.Status.CLOSED).order_by("-starts_on")[:12]
    accounts = [{"id": a.pk, "name": a.name, "kind": a.kind}
                for a in CashAccount.objects.filter(entity_id=eid, closed_at__isnull=True,
                                                    kind__in=("bank", "mobile_money"))]
    return JsonResponse({"periods": [s.summary(p) for p in rows], "accounts": accounts})


def _period(request, pk):
    p = PayPeriod.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    return p


@csrf_exempt
def prepare(request, pk):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    p = _period(request, pk)
    if p is None:
        return JsonResponse({"message": "Not found"}, status=404)
    try:
        return JsonResponse(s.prepare(actor=request.user, period=p))
    except (ValidationError, PermissionDenied, OmniDenied) as e:
        return _err(e)


def _batch(request, pk):
    return TransferBatch.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).select_related(
        "period", "entity").first()


def batch(request, pk: int):
    if denied := _auth(request):
        return denied
    b = _batch(request, pk)
    if b is None:
        return JsonResponse({"message": "Not found"}, status=404)
    try:
        return JsonResponse({"id": b.pk, "channel": b.channel, "state": b.state, "total": str(b.total),
                             "lines": s.lines(b, actor=request.user, reveal=request.GET.get("reveal") == "1")})
    except (PermissionDenied, OmniDenied) as e:
        return _err(e)


def batch_file(request, pk: int):
    if denied := _auth(request):
        return denied
    b = _batch(request, pk)
    if b is None:
        return JsonResponse({"message": "Not found"}, status=404)
    try:
        acc_id = request.GET.get("account", "")
        if acc_id and b.state != "executed":
            account = CashAccount.objects.filter(pk=acc_id, entity_id=b.entity_id).first()
            if account is not None:
                s.set_account(actor=request.user, batch=b, account=account)
        name, mime, content = s.file(b, actor=request.user, fmt=request.GET.get("format", ""))
    except (ValidationError, PermissionDenied, OmniDenied) as e:
        return _err(e)
    resp = HttpResponse(content, content_type=mime)
    resp["Content-Disposition"] = f'attachment; filename="{name}"'
    return resp


@csrf_exempt
def execute(request, pk: int):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    b = _batch(request, pk)
    if b is None:
        return JsonResponse({"message": "Not found"}, status=404)
    try:
        data = json.loads(request.body or b"{}")
        account = CashAccount.objects.filter(pk=data.get("account_id"), entity_id=b.entity_id).first()
        if account is None:
            raise ValidationError({"account": ["Choisissez le compte à débiter."]})
        on = dt.date.fromisoformat(data["date"]) if data.get("date") else None
        s.execute(actor=request.user, batch=b, account=account, on=on)
    except ValueError:
        return JsonResponse({"message": "Invalid data"}, status=400)
    except (ValidationError, PermissionDenied, OmniDenied) as e:
        return _err(e)
    return JsonResponse(s.summary(b.period))


urlpatterns = [
    path("payroll_bank_transfer/periods", periods),
    path("payroll_bank_transfer/periods/<uuid:pk>/prepare", prepare),
    path("payroll_bank_transfer/batches/<int:pk>", batch),
    path("payroll_bank_transfer/batches/<int:pk>/file", batch_file),
    path("payroll_bank_transfer/batches/<int:pk>/execute", execute),
]
