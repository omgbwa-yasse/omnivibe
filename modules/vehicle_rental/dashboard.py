"""R — business indicators of the module dashboard (/apps/vehicle_rental). Labels shown in French."""

from django.utils import timezone

from omni.vertical import Kpi, dashboard, live, ratio, total

from .models import Agreement, Damage, Deposit, Downtime, FleetVehicle, Reservation, TrafficFine

M = "vehicle_rental"


def _today():
    return timezone.localdate()


def _utilisation(e):
    fleet = live(FleetVehicle, e).exclude(status="retired")
    return ratio(fleet.filter(status="rented").count(), fleet.count())


dashboard(
    M,
    Kpi("utilisation", "Taux d'utilisation", _utilisation, "percent", "Véhicules loués / flotte en service"),
    Kpi("available", "Véhicules disponibles", lambda e: live(FleetVehicle, e, status="available").count()),
    Kpi(
        "departures",
        "Départs prévus aujourd'hui",
        lambda e: live(Reservation, e, status="confirmed", start__date=_today()).count(),
    ),
    Kpi(
        "overdue",
        "Retours en retard",
        lambda e: live(Agreement, e, status="open", planned_end__lt=timezone.now()).count(),
        tone="warn",
    ),
    Kpi(
        "insurance",
        "Assurances échues",
        lambda e: live(FleetVehicle, e, insurance_until__lt=_today()).exclude(status="retired").count(),
        tone="warn",
    ),
    Kpi(
        "revenue_month",
        "Chiffre du mois",
        lambda e: (
            total(
                live(Agreement, e, status="returned", in_at__year=_today().year, in_at__month=_today().month),
                "rental_amount",
            )
            + total(
                live(Agreement, e, status="returned", in_at__year=_today().year, in_at__month=_today().month),
                "extras_amount",
            )
        ),
        "money",
        "Contrats restitués ce mois-ci",
        "good",
    ),
    Kpi("downtime", "Véhicules immobilisés", lambda e: live(Downtime, e, status="open").count(), tone="warn"),
    Kpi("deposits", "Cautions détenues", lambda e: total(live(Deposit, e, status="held"), "amount"), "money"),
    Kpi("damages", "Dommages à décider", lambda e: live(Damage, e, status="open").count(), tone="warn"),
    Kpi("fines", "Contraventions à traiter", lambda e: live(TrafficFine, e, status="received").count(), tone="warn"),
    Kpi(
        "returns",
        "Retours prévus aujourd'hui",
        lambda e: live(Agreement, e, status="open", planned_end__date=_today()).count(),
    ),
)
