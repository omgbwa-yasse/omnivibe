import json

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.core.permissions import PermissionDenied as OmniDenied
from omni.core.permissions import accessible_entities

from . import services as s


def _entity(request, eid=None):
    try:
        eid = int(eid or request.GET.get("entity") or 0)
    except (TypeError, ValueError):
        eid = 0
    return accessible_entities(request.user).filter(pk=eid).first()


def _err(e: Exception) -> JsonResponse:
    if isinstance(e, (PermissionDenied, OmniDenied)):
        return JsonResponse({"message": "Forbidden"}, status=403)
    errors = getattr(e, "message_dict", None) or {"__all__": list(getattr(e, "messages", [str(e)]))}
    return JsonResponse({"message": " ".join(m for v in errors.values() for m in v), "errors": errors}, status=422)


def _call(request, fn, *, post: bool):
    if denied := _auth(request):
        return denied
    if post and request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    try:
        data = json.loads(request.body or b"{}") if post else {}
    except ValueError:
        return JsonResponse({"message": "Invalid JSON"}, status=400)
    entity = _entity(request, data.get("entity"))
    if entity is None:
        return JsonResponse({"message": "Forbidden"}, status=403)
    try:
        return JsonResponse(fn(entity, data), safe=False)
    except (ValidationError, PermissionDenied, OmniDenied) as e:
        return _err(e)


def lookup(request):
    return _call(request, lambda e, d: s.lookup(actor=request.user, entity=e, code=request.GET.get("code", "")),
                 post=False)


@csrf_exempt
def scan(request):
    return _call(request, lambda e, d: s.scan(actor=request.user, entity=e, code=str(d.get("code", "")),
                                              kind=str(d.get("kind", "")), quantity=d.get("quantity", "1"),
                                              warehouse=str(d.get("warehouse") or "")), post=True)


@csrf_exempt
def assign(request):
    return _call(request, lambda e, d: {"assigned": s.assign_codes(actor=request.user, entity=e,
                                                                    product_ids=d.get("product_ids"))}, post=True)


def labels(request):
    ids = [i for i in request.GET.get("ids", "").split(",") if i.isdigit()]
    return _call(request, lambda e, d: {"items": s.labels(actor=request.user, entity=e, ids=ids or None)},
                 post=False)


urlpatterns = [path("stock_barcode/lookup", lookup), path("stock_barcode/scan", scan),
               path("stock_barcode/assign", assign), path("stock_barcode/labels", labels)]
