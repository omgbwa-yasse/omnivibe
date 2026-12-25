"""R — business indicators of the module dashboard (/apps/farming). Labels shown in French."""

from django.utils import timezone

from omni.vertical import Kpi, dashboard, live, total

from .models import CropCycle, HarvestLot, Operation, Plot

M = "farming"


def _today():
    return timezone.localdate()


def _costs(e):
    ops = live(Operation, e, date__year=_today().year)
    return total(ops, "labour_cost") + total(ops, "machine_cost")


dashboard(
    M,
    Kpi(
        "area",
        "Surface cultivée (ha)",
        lambda e: total(live(CropCycle, e, status__in=["planned", "growing"]), "area_ha"),
    ),
    Kpi("plots", "Parcelles", lambda e: live(Plot, e).count()),
    Kpi("growing", "Cultures en place", lambda e: live(CropCycle, e, status="growing").count()),
    Kpi("harvest", "Récolte de l'année", lambda e: total(live(HarvestLot, e, date__year=_today().year), "quantity")),
    Kpi(
        "revenue",
        "Ventes de l'année",
        lambda e: total(live(HarvestLot, e, date__year=_today().year), "revenue"),
        "money",
        tone="good",
    ),
    Kpi("costs", "Coûts d'exploitation de l'année", _costs, "money", "Main-d'œuvre et machines"),
)
