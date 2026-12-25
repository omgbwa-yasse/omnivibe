import json

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import HttpResponse, JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from modules.accounting import permissions as P
from modules.accounting.models import FiscalYear
from omni.api import _auth
from omni.core.permissions import PermissionDenied as OmniDenied
from omni.core.permissions import accessible_entities, has_perm

from . import services as s
from .models import Package


def _err(e: Exception) -> JsonResponse:
    if isinstance(e, (PermissionDenied, OmniDenied)):
        return JsonResponse({"message": "Forbidden"}, status=403)
    errors = getattr(e, "message_dict", None) or {"__all__": list(getattr(e, "messages", [str(e)]))}
    return JsonResponse({"message": " ".join(m for v in errors.values() for m in v), "errors": errors}, status=422)


def _year(request, pk):
    fy = FiscalYear.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).select_related("ledger").first()
    if fy is None:
        return None, JsonResponse({"message": "Not found"}, status=404)
    if not has_perm(request.user, P.VIEW, entity_id=fy.entity_id):
        return None, JsonResponse({"message": "Forbidden"}, status=403)
    return fy, None


def years(request):
    if denied := _auth(request):
        return denied
    try:
        eid = int(request.GET.get("entity") or 0)
    except ValueError:
        return JsonResponse({"message": "Invalid entity"}, status=400)
    if not accessible_entities(request.user).filter(pk=eid).exists() or not has_perm(
        request.user, P.VIEW, entity_id=eid
    ):
        return JsonResponse({"message": "Forbidden"}, status=403)
    states = dict(Package.objects.filter(entity_id=eid).values_list("fiscal_year_id", "state"))
    items = [
        {
            "id": str(fy.pk),
            "name": fy.name,
            "start": fy.start.isoformat(),
            "end": fy.end.isoformat(),
            "year_state": fy.state,
            "state": states.get(fy.pk, "draft"),
        }
        for fy in FiscalYear.objects.filter(entity_id=eid, ledger__is_primary=True).order_by("-start")
    ]
    return JsonResponse({"items": items})


def detail(request, pk):
    if denied := _auth(request):
        return denied
    fy, bad = _year(request, pk)
    if bad:
        return bad
    return JsonResponse(s.view(fy) | {"can_act": has_perm(request.user, P.CLOSE, entity_id=fy.entity_id)})


def export(request, pk):
    if denied := _auth(request):
        return denied
    fy, bad = _year(request, pk)
    if bad:
        return bad
    resp = HttpResponse(s.export_csv(fy), content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="DSF-{fy.name}.csv"'
    return resp


@csrf_exempt
def act(request, pk, action):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    fy, bad = _year(request, pk)
    if bad:
        return bad
    try:
        b = json.loads(request.body or b"{}")
        if action == "identity":
            s.set_identity(actor=request.user, fy=fy, data=b)
        elif action == "freeze":
            s.freeze(actor=request.user, fy=fy)
        else:
            s.file(actor=request.user, fy=fy, reference=str(b.get("reference", "")), filed_on=b.get("filed_on") or None)
    except json.JSONDecodeError:
        return JsonResponse({"message": "Invalid JSON"}, status=400)
    except (ValidationError, PermissionDenied, OmniDenied) as e:
        return _err(e)
    return JsonResponse(s.view(fy))


urlpatterns = [
    path("accounting_dsf_cm/years", years),
    path("accounting_dsf_cm/years/<uuid:pk>", detail),
    path("accounting_dsf_cm/years/<uuid:pk>/export", export),
    *[path(f"accounting_dsf_cm/years/<uuid:pk>/{a}", act, {"action": a}) for a in ("identity", "freeze", "file")],
]
