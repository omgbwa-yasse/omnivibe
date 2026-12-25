import csv
import io
import json

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import HttpResponse, JsonResponse
from django.urls import path
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from modules.payroll import permissions as P
from modules.payroll.models import Declaration
from omni.api import _auth
from omni.core.permissions import PermissionDenied as OmniDenied
from omni.core.permissions import accessible_entities, has_perm

from . import services as s


def _err(e: Exception) -> JsonResponse:
    if isinstance(e, (PermissionDenied, OmniDenied)):
        return JsonResponse({"message": "Forbidden"}, status=403)
    errors = getattr(e, "message_dict", None) or {"__all__": list(getattr(e, "messages", [str(e)]))}
    return JsonResponse({"message": " ".join(m for v in errors.values() for m in v), "errors": errors}, status=422)


def _scope(request):
    try:
        eid = int(request.GET.get("entity") or 0)
        year = int(request.GET.get("year") or timezone.localdate().year)
    except ValueError:
        return None, None, JsonResponse({"message": "Invalid parameters"}, status=400)
    if not accessible_entities(request.user).filter(pk=eid).exists() or not has_perm(
        request.user, P.REPORT, entity_id=eid
    ):
        return None, None, JsonResponse({"message": "Forbidden"}, status=403)
    return eid, year, None


def board(request):
    if denied := _auth(request):
        return denied
    eid, year, bad = _scope(request)
    if bad:
        return bad
    data = s.board(eid, year)
    data["can_act"] = has_perm(request.user, P.CLOSE, entity_id=eid)
    return JsonResponse(data)


def annual(request):
    if denied := _auth(request):
        return denied
    eid, year, bad = _scope(request)
    if bad:
        return bad
    data = s.annual(eid, year, request.GET.get("code") or "DIPE")
    if request.GET.get("format") != "csv":
        return JsonResponse(data)
    out = io.StringIO()
    w = csv.writer(out, delimiter=";")
    w.writerow(["Matricule", "Nom", "N° CNPS", "Mois", *data["columns"]])
    for r in data["rows"]:
        w.writerow([r["number"], r["name"], r["social_number"], r["months"], *(r[c] for c in data["columns"])])
    w.writerow(["", "Total", "", "", *(data["totals"][c] for c in data["columns"])])
    resp = HttpResponse("\ufeff" + out.getvalue(), content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="{data["code"]}-{year}-annuel.csv"'
    return resp


@csrf_exempt
def act(request, pk, action):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    d = Declaration.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if d is None:
        return JsonResponse({"message": "Not found"}, status=404)
    try:
        b = json.loads(request.body or b"{}")
        if action == "file":
            f = s.file(
                actor=request.user, declaration=d, reference=str(b.get("reference", "")), filed_on=b.get("filed_on")
            )
        else:
            f = s.pay(
                actor=request.user,
                declaration=d,
                amount=b.get("amount"),
                receipt=str(b.get("receipt", "")),
                paid_on=b.get("paid_on"),
            )
    except json.JSONDecodeError:
        return JsonResponse({"message": "Invalid JSON"}, status=400)
    except (ValidationError, PermissionDenied, OmniDenied) as e:
        return _err(e)
    return JsonResponse(s.row(f, timezone.localdate(), 5))


urlpatterns = [
    path("payroll_cm_declarations/board", board),
    path("payroll_cm_declarations/annual", annual),
    path("payroll_cm_declarations/declarations/<uuid:pk>/file", act, {"action": "file"}),
    path("payroll_cm_declarations/declarations/<uuid:pk>/pay", act, {"action": "pay"}),
]
