"""R — business indicators of the module dashboard (/apps/tontines). Labels shown in French."""

from django.utils import timezone

from omni.vertical import Kpi, dashboard, link_kpis, live, ratio, total

from .models import AidRequest, Contribution, Debt, FundMovement, Loan, Payout, Session, Tontine, TontineMember

M = "tontines"


def _today():
    return timezone.localdate()


def _paid_rate(e):
    rows = live(Contribution, e, session__status="closed")
    return ratio(rows.filter(late=False).count(), rows.count())


dashboard(
    M,
    Kpi("running", "Tontines actives", lambda e: live(Tontine, e, status="running").count()),
    Kpi(
        "members", "Membres actifs", lambda e: live(TontineMember, e, is_active=True, tontine__status="running").count()
    ),
    Kpi("next_session", "Séances à venir", lambda e: live(Session, e, status="planned", date__gte=_today()).count()),
    Kpi(
        "pot_year",
        "Cagnottes versées de l'année",
        lambda e: total(live(Session, e, status="closed", date__year=_today().year), "pot"),
        "money",
    ),
    Kpi(
        "on_time",
        "Cotisations à l'heure",
        _paid_rate,
        "percent",
        "Cotisations sans retard / cotisations des séances closes",
        "good",
    ),
    Kpi(
        "penalties",
        "Pénalités de l'année",
        lambda e: total(live(Session, e, date__year=_today().year), "penalties"),
        "money",
    ),
    Kpi("debts", "Dettes ouvertes", lambda e: live(Debt, e, status__in=["open", "guarantor"]).count(), tone="warn"),
    Kpi("pots_due", "Lots à verser", lambda e: total(live(Payout, e, status="due"), "net"), "money"),
    Kpi("loans", "Prêts en cours", lambda e: live(Loan, e, status="disbursed").count()),
    Kpi("aid", "Demandes d'aide à traiter",
        lambda e: live(AidRequest, e, status__in=["requested", "approved"]).count()),
    Kpi("fund", "Caisse de solidarité", lambda e: total(live(FundMovement, e), "amount"), "money"),
)

# Indicators open the matching list (UX lot 2).
link_kpis(M, {
    "running": "tontines?state=running",
    "pots_due": "payouts?state=due",
    "loans": "loans?state=disbursed",
    "aid": "aid",
})
