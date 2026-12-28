import datetime as dt

from django.http import JsonResponse
from django.urls import path

from omni.api import _auth
from omni.vertical import VResource, _error, side_menu

from . import services as s
from .models import AlertLevel, VarianceAlert
from .workflows import alert_flow

M = "budgets_control"
levels = VResource(
    model=AlertLevel,
    endpoint=f"{M}/levels",
    module=M,
    label="Seuils d'alerte",
    fields=["id", "entity_id", "code", "name", "threshold", "tone", "notify", "order", "is_active"],
    writable=["code", "name", "threshold", "tone", "notify", "order", "is_active"],
    filters=set(),
    ordering="threshold",
)
alerts = VResource(
    model=VarianceAlert,
    endpoint=f"{M}/alerts",
    module=M,
    label="Écarts budgétaires",
    group="Pilotage",
    workflow=alert_flow,
    fields=[
        "id",
        "entity_id",
        "line_label",
        "level_id",
        "month",
        "expected",
        "actual",
        "gap_percent",
        "explanation",
        "status",
    ],
    writable=["explanation"],
    filters={"level_id"},
    ordering="-month",
)


def _dates(request):
    today = dt.date.today()
    return (
        dt.date.fromisoformat(request.GET.get("start") or f"{today.year}-01-01"),
        dt.date.fromisoformat(request.GET.get("end") or today.isoformat()),
    )


def variance(request, budget_id):
    """GET /api/v1/budgets_control/budgets/<id>/variance?on=YYYY-MM-DD"""
    if denied := _auth(request):
        return denied
    from modules.budgets.models import Budget
    from omni.core.permissions import accessible_entities

    budget = Budget.objects.filter(pk=budget_id, entity__in=accessible_entities(request.user)).first()
    if budget is None:
        return JsonResponse({"message": "Not found"}, status=404)
    try:
        on = dt.date.fromisoformat(request.GET["on"]) if request.GET.get("on") else None
        return JsonResponse(s.variance_report(actor=request.user, budget=budget, on=on))
    except Exception as exc:  # noqa: BLE001
        return _error(exc)


def profitability(request):
    """GET /api/v1/budgets_control/profitability?entity=&by=product|customer|section&start=&end="""
    if denied := _auth(request):
        return denied
    try:
        start, end = _dates(request)
        return JsonResponse(
            s.profitability(
                actor=request.user,
                entity_id=int(request.GET["entity"]),
                start=start,
                end=end,
                by=request.GET.get("by", "product"),
            )
        )
    except (KeyError, ValueError):
        return JsonResponse({"message": "entity is required"}, status=400)
    except Exception as exc:  # noqa: BLE001
        return _error(exc)


urlpatterns = [
    path(f"{M}/budgets/<int:budget_id>/variance", variance),
    path(f"{M}/profitability", profitability),
    *levels.urls(),
    *alerts.urls(),
]

from . import dashboard  # noqa: E402,F401

side_menu(M, "alerts", counts={"alerts": "status=open"})
