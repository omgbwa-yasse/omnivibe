"""R — business indicators of the module dashboard (/apps/property_rental). Labels shown in French."""

import datetime as dt

from django.utils import timezone

from omni.vertical import Kpi, dashboard, live, ratio, total

from .models import Incident, Lease, OwnerStatement, Property, RentCall, TenantPayment

M = "property_rental"


def _today():
    return timezone.localdate()


def _occupancy(e):
    props = live(Property, e).exclude(status="unavailable")
    return ratio(props.filter(status="let").count(), props.count())


def _unpaid(e):
    calls = live(RentCall, e, status__in=["due", "partial"])
    return total(calls, "total") - total(calls, "amount_paid")


dashboard(
    M,
    Kpi("occupancy", "Taux d'occupation", _occupancy, "percent", "Biens loués / biens disponibles ou loués"),
    Kpi("active_leases", "Baux en cours", lambda e: live(Lease, e, status__in=["active", "notice"]).count()),
    Kpi(
        "monthly_rent",
        "Loyers mensuels",
        lambda e: total(live(Lease, e, status__in=["active", "notice"]), "rent"),
        "money",
        "Loyers hors charges des baux en cours",
    ),
    Kpi("unpaid", "Impayés", _unpaid, "money", "Appels de loyer non soldés", "warn"),
    Kpi(
        "late_calls",
        "Appels en retard",
        lambda e: live(RentCall, e, status__in=["due", "partial"], due_date__lt=_today()).count(),
        tone="warn",
    ),
    Kpi("open_incidents", "Incidents ouverts", lambda e: live(Incident, e, status__in=["open", "in_progress"]).count()),
    Kpi(
        "collected_month",
        "Encaissé ce mois",
        lambda e: total(live(TenantPayment, e, date__gte=_today().replace(day=1)).exclude(method="credit"), "amount"),
        "money",
    ),
    Kpi(
        "deposits_to_refund",
        "Dépôts à restituer",
        lambda e: total(live(Lease, e, status="ended", deposit_refunded_on__isnull=True), "deposit_refunded"),
        "money",
        "Baux terminés dont le dépôt n'est pas encore rendu",
        "warn",
    ),
    Kpi(
        "statements_to_pay",
        "Relevés à reverser",
        lambda e: total(live(OwnerStatement, e, status="validated"), "net"),
        "money",
        "Relevés de gérance validés non payés aux propriétaires",
    ),
    Kpi(
        "leases_ending",
        "Baux qui finissent sous 60 jours",
        lambda e: live(
            Lease, e, status__in=["active", "notice"], end_date__lte=_today() + dt.timedelta(days=60)
        ).count(),
    ),
)
