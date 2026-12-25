"""R — business indicators of the module dashboard (/apps/condominium). Labels shown in French."""

from django.utils import timezone

from omni.vertical import Kpi, dashboard, live, ratio, total

from .models import Assembly, Budget, Expense, FundCall, Works

M = "condominium"


def _today():
    return timezone.localdate()


def _consumed(e):
    budgets = live(Budget, e, status="voted")
    return ratio(total(live(Expense, e, budget__in=budgets), "amount"), total(budgets, "total"))


dashboard(
    M,
    Kpi("voted_budgets", "Budgets votés", lambda e: total(live(Budget, e, status="voted"), "total"), "money"),
    Kpi("consumed", "Budget consommé", _consumed, "percent", "Dépenses / budgets votés"),
    Kpi("called", "Fonds appelés", lambda e: total(live(FundCall, e, status="issued"), "total"), "money"),
    Kpi(
        "expenses_year",
        "Dépenses de l'année",
        lambda e: total(live(Expense, e, date__year=_today().year), "amount"),
        "money",
    ),
    Kpi(
        "next_assemblies",
        "Assemblées à venir",
        lambda e: live(Assembly, e, status__in=["planned", "convened"], date__gte=_today()).count(),
    ),
    Kpi("works", "Travaux en cours", lambda e: live(Works, e, status__in=["approved", "in_progress"]).count()),
)
