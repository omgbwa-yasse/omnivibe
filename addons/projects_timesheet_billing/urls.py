import datetime as dt
import json

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from modules.contacts.models import Contact
from modules.projects import permissions as P
from modules.projects.models import Project, ProjectTask
from omni.api import _auth
from omni.core.permissions import PermissionDenied as OmniDenied
from omni.core.permissions import accessible_entities, has_perm

from . import services as s
from .models import TimeEntry


def _err(e: Exception) -> JsonResponse:
    if isinstance(e, (PermissionDenied, OmniDenied)):
        return JsonResponse({"message": "Forbidden"}, status=403)
    errors = getattr(e, "message_dict", None) or {"__all__": list(getattr(e, "messages", [str(e)]))}
    return JsonResponse({"message": " ".join(m for v in errors.values() for m in v), "errors": errors}, status=422)


def _project(request, pk):
    p = Project.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if p is None:
        return None, JsonResponse({"message": "Not found"}, status=404)
    if not has_perm(request.user, P.VIEW, entity_id=p.entity_id):
        return None, JsonResponse({"message": "Forbidden"}, status=403)
    return p, None


def _date(v):
    return dt.date.fromisoformat(v) if v else None


def detail(request, pk):
    if denied := _auth(request):
        return denied
    p, bad = _project(request, pk)
    return bad or JsonResponse(s.summary(p, request.user))


@csrf_exempt
def act(request, pk, action):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    p, bad = _project(request, pk)
    if bad:
        return bad
    try:
        b = json.loads(request.body or b"{}")
        if action == "entries":
            link = ProjectTask.objects.filter(pk=b.get("link"), project=p).first() if b.get("link") else None
            billable = str(b.get("billable", "true")).lower() not in ("false", "0", "off", "")
            s.record(
                actor=request.user,
                project=p,
                hours=b.get("hours"),
                date=_date(b.get("date")),
                note=str(b.get("note") or ""),
                billable=billable,
                link=link,
            )
        elif action == "settings":
            customer = None
            if b.get("customer"):
                customer = Contact.objects.filter(pk=b["customer"], entity_id=p.entity_id).first()
                if customer is None:
                    raise ValidationError({"customer": ["Client inconnu."]})
            rates = {k.removeprefix("rate_"): v for k, v in b.items() if k.startswith("rate_")}
            s.configure(
                actor=request.user, project=p, customer=customer, hourly_rate=b.get("hourly_rate"), member_rates=rates
            )
        else:
            doc = s.invoice(actor=request.user, project=p, until=_date(b.get("until")))
            return JsonResponse({"invoice": doc.number, "invoice_id": doc.pk})
    except (ValueError, json.JSONDecodeError):
        return JsonResponse({"message": "Invalid parameters"}, status=400)
    except (ValidationError, PermissionDenied, OmniDenied) as e:
        return _err(e)
    return JsonResponse(s.summary(p, request.user))


@csrf_exempt
def delete(request, pk):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    e = TimeEntry.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).select_related("project").first()
    if e is None:
        return JsonResponse({"message": "Not found"}, status=404)
    try:
        s.delete(actor=request.user, entry=e)
    except (ValidationError, PermissionDenied, OmniDenied) as err:
        return _err(err)
    return JsonResponse({"deleted": True})


urlpatterns = [
    path("projects_timesheet_billing/projects/<str:pk>", detail),
    *[
        path(f"projects_timesheet_billing/projects/<str:pk>/{a}", act, {"action": a})
        for a in ("entries", "settings", "invoice")
    ],
    path("projects_timesheet_billing/entries/<int:pk>/delete", delete),
]
