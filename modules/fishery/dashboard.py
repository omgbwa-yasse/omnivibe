"""R — business indicators of the module dashboard (/apps/fishery). Labels shown in French."""

import datetime as dt

from django.utils import timezone

from omni.vertical import Kpi, dashboard, live, total

from .models import Catch, FeedLog, Licence, Stocking, Trip, WaterReading

M = "fishery"


def _today():
    return timezone.localdate()


def _biomass(e):
    return sum((s.count or 0) * (s.avg_g or 0) / 1000 for s in live(Stocking, e, status="growing"))


dashboard(
    M,
    Kpi("biomass", "Biomasse en élevage (kg)", _biomass, hint="Effectif × poids moyen des lots en croissance"),
    Kpi(
        "feed_month",
        "Aliment du mois",
        lambda e: total(live(FeedLog, e, date__year=_today().year, date__month=_today().month), "cost"),
        "money",
    ),
    Kpi(
        "alerts",
        "Alertes d'oxygène (7 j)",
        lambda e: live(WaterReading, e, at__date__gte=_today() - dt.timedelta(days=7), oxygen_mg_l__lt=4).count(),
        "number",
        "Relevés sous 4 mg/l",
        "warn",
    ),
    Kpi("at_sea", "Navires en mer", lambda e: live(Trip, e, status="at_sea").count()),
    Kpi(
        "landings",
        "Débarquements de l'année (kg)",
        lambda e: total(live(Catch, e, trip__returned_at__year=_today().year), "weight_kg"),
    ),
    Kpi(
        "revenue",
        "Ventes de pêche de l'année",
        lambda e: total(live(Catch, e, trip__returned_at__year=_today().year), "revenue"),
        "money",
        tone="good",
    ),
    Kpi("licences", "Licences échues", lambda e: live(Licence, e, valid_to__lt=_today()).count(), tone="warn"),
)
