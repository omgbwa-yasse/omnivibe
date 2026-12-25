"""R — business indicators of the module dashboard (/apps/passenger_transport). Labels shown in French."""

from django.utils import timezone

from omni.vertical import Kpi, dashboard, live, ratio, total

from .models import Bus, CashRemittance, Complaint, Parcel, SeatHold, Ticket, Trip

M = "passenger_transport"


def _today():
    return timezone.localdate()


def _fill(e):
    trips = live(Trip, e, departure__date=_today()).exclude(status="cancelled").select_related("bus")
    seats = sum(t.bus.seats for t in trips if t.bus_id)
    sold = live(Ticket, e, trip__in=trips).exclude(status="cancelled").count()
    return ratio(sold, seats)


dashboard(
    M,
    Kpi(
        "trips_today",
        "Voyages du jour",
        lambda e: live(Trip, e, departure__date=_today()).exclude(status="cancelled").count(),
    ),
    Kpi("fill", "Taux de remplissage du jour", _fill, "percent", "Billets vendus / places offertes"),
    Kpi(
        "tickets_today",
        "Recette billets du jour",
        lambda e: total(live(Ticket, e, trip__departure__date=_today()).exclude(status="cancelled"), "price"),
        "money",
    ),
    Kpi(
        "parcels_waiting",
        "Colis à livrer",
        lambda e: live(Parcel, e, status__in=["registered", "loaded", "arrived"]).count(),
    ),
    Kpi(
        "parcels_revenue",
        "Recette colis du mois",
        lambda e: total(
            live(Parcel, e, trip__departure__year=_today().year, trip__departure__month=_today().month).exclude(
                status="returned"
            ),
            "price",
        ),
        "money",
    ),
    Kpi(
        "no_show",
        "Absents du mois",
        lambda e: live(Ticket, e, status="no_show", trip__departure__month=_today().month).count(),
    ),
    Kpi(
        "delayed",
        "Départs du jour en retard",
        lambda e: live(Trip, e, departure__date=_today(), delay_minutes__gt=0).count(),
        tone="warn",
    ),
    Kpi("holds", "Places réservées non payées", lambda e: live(SeatHold, e, status="held").count()),
    Kpi("buses_down", "Bus immobilisés", lambda e: live(Bus, e, status="maintenance").count(), tone="warn"),
    Kpi(
        "cash_gaps",
        "Versements à vérifier",
        lambda e: live(CashRemittance, e, status__in=["open", "disputed"]).count(),
        tone="warn",
    ),
    Kpi("complaints", "Réclamations ouvertes", lambda e: live(Complaint, e, status="open").count()),
)
