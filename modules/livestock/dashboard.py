"""R — business indicators of the module dashboard (/apps/livestock). Labels shown in French."""

import datetime as dt

from django.utils import timezone

from omni.vertical import Kpi, dashboard, live, ratio, total

from .models import Animal, Batch, Breeding, Feeding, Mortality, Sale

M = "livestock"


def _today():
    return timezone.localdate()


def _mortality(e):
    batches = live(Batch, e, status="active")
    return ratio(total(live(Mortality, e, batch__in=batches), "count"), total(batches, "initial_count"))


dashboard(
    M,
    Kpi("animals", "Animaux présents", lambda e: live(Animal, e, status="alive").count()),
    Kpi("batch_heads", "Sujets en bandes", lambda e: total(live(Batch, e, status="active"), "count")),
    Kpi(
        "mortality",
        "Mortalité des bandes",
        _mortality,
        "percent",
        "Morts / effectif de départ des bandes actives",
        "warn",
    ),
    Kpi(
        "births",
        "Mises bas attendues sous 30 jours",
        lambda e: live(
            Breeding, e, status__in=["served", "pregnant"], expected_on__lte=_today() + dt.timedelta(days=30)
        ).count(),
    ),
    Kpi(
        "feed_month",
        "Aliment du mois",
        lambda e: total(live(Feeding, e, date__year=_today().year, date__month=_today().month), "cost"),
        "money",
    ),
    Kpi(
        "sales_year",
        "Ventes de l'année",
        lambda e: total(live(Sale, e, date__year=_today().year), "amount"),
        "money",
        tone="good",
    ),
)
