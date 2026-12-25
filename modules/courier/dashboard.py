"""R — business indicators of the module dashboard (/apps/courier). Labels shown in French."""

from django.utils import timezone

from omni.vertical import Kpi, dashboard, live, ratio, total

from .models import CashRemittance, Courier, CourierOrder, Incident, Route

M = "courier"


def _today():
    return timezone.localdate()


def _success(e):
    done = live(CourierOrder, e, status__in=["delivered", "failed"])
    return ratio(done.filter(status="delivered").count(), done.count())


dashboard(
    M,
    Kpi("to_assign", "Courses à affecter", lambda e: live(CourierOrder, e, status="created").count(), tone="warn"),
    Kpi(
        "in_progress", "Courses en cours", lambda e: live(CourierOrder, e, status__in=["assigned", "picked_up"]).count()
    ),
    Kpi("couriers", "Coursiers disponibles", lambda e: live(Courier, e, status="available").count()),
    Kpi("success", "Taux de livraison", _success, "percent", "Livrées / (livrées + échecs)", "good"),
    Kpi(
        "revenue_today",
        "Chiffre du jour",
        lambda e: total(live(CourierOrder, e, status="delivered", delivered_at__date=_today()), "price"),
        "money",
    ),
    Kpi(
        "cod_due",
        "Contre-remboursements à reverser",
        lambda e: total(live(CourierOrder, e, status="delivered", cod_remitted=False), "cod_amount"),
        "money",
        tone="warn",
    ),
    Kpi("routes", "Tournées en cours", lambda e: live(Route, e, status="started").count()),
    Kpi("incidents", "Incidents ouverts", lambda e: live(Incident, e, status="open").count(), tone="warn"),
    Kpi(
        "disputed",
        "Remises d'espèces contestées",
        lambda e: live(CashRemittance, e, status="disputed").count(),
        tone="warn",
    ),
    Kpi(
        "late",
        "Courses livrées en retard (jour)",
        lambda e: live(CourierOrder, e, late=True, delivered_at__date=_today()).count(),
        tone="warn",
    ),
)
