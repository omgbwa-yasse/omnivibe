"""R — indicators of /apps/manufacturing."""

from django.db.models import F, Sum
from django.utils import timezone

from omni.vertical import Kpi, dashboard, live, ratio, total

from .models import ManufacturingOrder, ScrapRecord, WorkOrder

M = "manufacturing"


def _scrap_rate(e):
    month = timezone.localdate().replace(day=1)
    done = live(ManufacturingOrder, e, status="done", done_on__gte=month)
    return ratio(total(done, "scrap_quantity"), total(done, "produced_quantity") + total(done, "scrap_quantity"))


def _cost_gap(e):
    done = live(ManufacturingOrder, e, status="done")
    actual = done.aggregate(s=Sum(F("material_cost") + F("labour_cost")))["s"] or 0
    planned = total(done, "planned_cost")
    return ratio(actual - planned, planned)


dashboard(
    M,
    Kpi("running", "OF en cours", lambda e: live(ManufacturingOrder, e, status="in_progress").count()),
    Kpi("to_start", "OF à lancer", lambda e: live(ManufacturingOrder, e, status="confirmed").count(), tone="warn"),
    Kpi(
        "produced",
        "Produit ce mois",
        lambda e: total(
            live(ManufacturingOrder, e, status="done", done_on__gte=timezone.localdate().replace(day=1)),
            "produced_quantity",
        ),
        "number",
    ),
    Kpi("scrap", "Taux de rebut du mois", _scrap_rate, "percent", "Rebuts / (bons + rebuts)"),
    Kpi("cost_gap", "Écart de coût", _cost_gap, "percent", "Coût réel − coût prévu, OF terminés"),
    Kpi("ops", "Opérations en cours", lambda e: live(WorkOrder, e, status="running").count()),
    Kpi("scraps", "Déclarations de rebut", lambda e: live(ScrapRecord, e).count()),
)
