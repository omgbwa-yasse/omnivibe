"""R — business indicators of the module dashboard (/apps/insurance_brokerage). Labels shown in French."""

import datetime as dt

from django.db.models import F
from django.utils import timezone

from omni.vertical import Kpi, dashboard, link_kpis, live, total

from .models import Claim, Complaint, IntroducerCommission, Policy, PremiumInstallment, Quote, Remittance

M = "insurance_brokerage"


def _today():
    return timezone.localdate()


LIVE = ["issued", "active"]

dashboard(
    M,
    Kpi("late_installments", "Échéances de prime en retard",
        lambda e: live(PremiumInstallment, e, due_on__lt=_today(), paid__lt=F("amount"),
                       policy__status__in=["issued", "active", "suspended"]).count(), tone="warn"),
    Kpi("indemnities", "Indemnités à reverser aux clients",
        lambda e: total(live(Claim, e), "received") - total(live(Claim, e), "paid_to_client"), "money", tone="warn"),
    Kpi("complaints", "Réclamations ouvertes", lambda e: live(Complaint, e).exclude(status="closed").count()),
    Kpi("introducers", "Commissions d'apporteurs dues",
        lambda e: total(live(IntroducerCommission, e, status="due"), "amount"), "money"),
    Kpi("policies", "Contrats en vigueur", lambda e: live(Policy, e, status__in=LIVE).count()),
    Kpi(
        "premiums",
        "Primes en portefeuille",
        lambda e: total(live(Policy, e, status__in=LIVE), "total_premium"),
        "money",
    ),
    Kpi(
        "commissions",
        "Commissions de l'année",
        lambda e: total(
            live(Policy, e, start__year=_today().year).exclude(status__in=["draft", "cancelled"]), "commission"
        ),
        "money",
        tone="good",
    ),
    Kpi(
        "renewals",
        "Échéances sous 30 jours",
        lambda e: live(
            Policy, e, status__in=LIVE, end__gte=_today(), end__lte=_today() + dt.timedelta(days=30)
        ).count(),
        tone="warn",
    ),
    Kpi(
        "unpaid",
        "Primes non encaissées",
        lambda e: (
            total(live(Policy, e, status__in=LIVE), "total_premium") - total(live(Policy, e, status__in=LIVE), "paid")
        ),
        "money",
        tone="warn",
    ),
    Kpi(
        "open_claims",
        "Sinistres ouverts",
        lambda e: live(Claim, e, status__in=["declared", "sent", "expertise"]).count(),
    ),
    Kpi("quotes", "Devis en cours", lambda e: live(Quote, e, status="open").count()),
    Kpi("to_remit", "Bordereaux à régler", lambda e: total(live(Remittance, e, status="sent"), "net"), "money"),
)

# Indicators open the matching list (UX lot 2).
link_kpis(M, {
    "introducers": "introducer-commissions?state=due",
    "policies": "policies",
    "quotes": "quotes?state=open",
    "to_remit": "remittances?state=sent",
})
