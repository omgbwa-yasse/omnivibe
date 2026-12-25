"""R — business indicators of the module dashboard (/apps/real_estate_agency). Labels shown in French."""

from django.utils import timezone

from omni.vertical import Kpi, dashboard, live, ratio, total

from .models import Deal, Lead, Mandate, Offer, Visit

M = "real_estate_agency"


def _today():
    return timezone.localdate()


def _conversion(e):
    leads = live(Lead, e).exclude(status="open")
    return ratio(leads.filter(status="won").count(), leads.count())


dashboard(
    M,
    Kpi("active_mandates", "Mandats actifs", lambda e: live(Mandate, e, status__in=["active", "under_offer"]).count()),
    Kpi(
        "portfolio",
        "Valeur du portefeuille",
        lambda e: total(live(Mandate, e, status__in=["active", "under_offer"]), "asking_price"),
        "money",
        "Prix demandés des mandats actifs",
    ),
    Kpi(
        "visits_planned",
        "Visites à venir",
        lambda e: live(Visit, e, status="planned", scheduled_at__date__gte=_today()).count(),
    ),
    Kpi("open_offers", "Offres en attente", lambda e: live(Offer, e, status="submitted").count()),
    Kpi(
        "commissions",
        "Commissions signées",
        lambda e: total(live(Deal, e).exclude(status="cancelled"), "commission"),
        "money",
        "Honoraires des ventes signées ou conclues",
        "good",
    ),
    Kpi("conversion", "Taux de transformation", _conversion, "percent", "Demandes gagnées / demandes traitées"),
)
