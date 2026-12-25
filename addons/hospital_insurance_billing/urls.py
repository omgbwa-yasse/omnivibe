import datetime as dt
import json

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import HttpResponse, JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.core.permissions import PermissionDenied as OmniDenied
from omni.core.permissions import accessible_entities, has_perm
from omni.sector import RuleError

from . import services as s
from .models import Claim

VIEW = "hospital.view_encounter"


def _err(e: Exception) -> JsonResponse:
    if isinstance(e, (PermissionDenied, OmniDenied)):
        return JsonResponse({"message": "Forbidden"}, status=403)
    errors = getattr(e, "message_dict", None) or {"__all__": list(getattr(e, "messages", [str(e)]))}
    return JsonResponse({"message": " ".join(m for v in errors.values() for m in v), "errors": errors}, status=422)


def _ok(user, eid: int, perm: str = VIEW) -> bool:
    return accessible_entities(user).filter(pk=eid).exists() and has_perm(user, perm, entity_id=eid)


@csrf_exempt
def claims(request):
    if denied := _auth(request):
        return denied
    if request.method == "POST":
        try:
            b = json.loads(request.body or b"{}")
            eid = int(b.get("entity") or 0)
            until = dt.date.fromisoformat(b["until"]) if b.get("until") else None
            insurer = str(b.get("insurer") or "")
        except (ValueError, TypeError, json.JSONDecodeError):
            return JsonResponse({"message": "Invalid parameters"}, status=400)
        if not _ok(request.user, eid):
            return JsonResponse({"message": "Forbidden"}, status=403)
        try:
            c = s.create(actor=request.user, entity_id=eid, insurer_id=insurer, until=until)
        except (ValidationError, PermissionDenied, OmniDenied) as e:
            return _err(e)
        return JsonResponse(s.detail(c), status=201)
    try:
        eid = int(request.GET.get("entity") or 0)
    except ValueError:
        return JsonResponse({"message": "Invalid entity"}, status=400)
    if not _ok(request.user, eid):
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse(
        {
            "pending": s.pending_by_insurer(eid),
            "items": [s.row(c) for c in Claim.objects.filter(entity_id=eid).select_related("insurer")[:100]],
            "rejections": s.rejections(eid),
            "can_act": has_perm(request.user, s.PERM, entity_id=eid),
        }
    )


def _claim(request, pk):
    c = Claim.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).select_related("insurer").first()
    if c is None:
        return None, JsonResponse({"message": "Not found"}, status=404)
    if not has_perm(request.user, VIEW, entity_id=c.entity_id):
        return None, JsonResponse({"message": "Forbidden"}, status=403)
    return c, None


def detail(request, pk):
    if denied := _auth(request):
        return denied
    c, bad = _claim(request, pk)
    return bad or JsonResponse(s.detail(c) | {"can_act": has_perm(request.user, s.PERM, entity_id=c.entity_id)})


def export(request, pk):
    if denied := _auth(request):
        return denied
    c, bad = _claim(request, pk)
    if bad:
        return bad
    resp = HttpResponse(s.export_csv(c), content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="{c.number}.csv"'
    return resp


@csrf_exempt
def act(request, pk, action):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    c, bad = _claim(request, pk)
    if bad:
        return bad
    try:
        b = json.loads(request.body or b"{}")
        if action == "submit":
            c = s.submit(actor=request.user, claim=c)
        else:
            decisions = b.get("decisions") or {}
            for k, v in b.items():  # flat form fields: accepted_<line>, reason_<line>
                if k.startswith(("accepted_", "reason_")):
                    field, line = k.split("_", 1)
                    decisions.setdefault(line, {})[field] = v
            c = s.settle(actor=request.user, claim=c, decisions=decisions, reference=str(b.get("reference") or ""))
    except json.JSONDecodeError:
        return JsonResponse({"message": "Invalid JSON"}, status=400)
    except (ValidationError, RuleError, PermissionDenied, OmniDenied) as e:
        return _err(e)
    return JsonResponse(s.detail(c))


urlpatterns = [
    path("hospital_insurance_billing/claims", claims),
    path("hospital_insurance_billing/claims/<int:pk>", detail),
    path("hospital_insurance_billing/claims/<int:pk>/export", export),
    path("hospital_insurance_billing/claims/<int:pk>/submit", act, {"action": "submit"}),
    path("hospital_insurance_billing/claims/<int:pk>/settle", act, {"action": "settle"}),
]
