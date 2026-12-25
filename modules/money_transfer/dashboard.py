"""R — business indicators of the module dashboard (/apps/money_transfer). Labels shown in French."""

from django.db.models import F
from django.utils import timezone

from omni.vertical import Kpi, dashboard, link_kpis, live, total

from .models import Exchange, Float, FloatRequest, TillCount, Transfer

M = "money_transfer"


def _today():
    return timezone.localdate()


def _month(e):
    return live(Transfer, e, sent_at__year=_today().year, sent_at__month=_today().month).exclude(
        status__in=["draft", "cancelled", "rejected"]
    )


dashboard(
    M,
    Kpi(
        "sent_today",
        "Transferts du jour",
        lambda e: (
            live(Transfer, e, sent_at__date=_today()).exclude(status__in=["draft", "cancelled", "rejected"]).count()
        ),
    ),
    Kpi("volume_month", "Volume du mois", lambda e: total(_month(e), "amount"), "money"),
    Kpi("fees_month", "Frais perçus du mois", lambda e: total(_month(e), "fee"), "money", tone="good"),
    Kpi(
        "to_pay",
        "En attente de paiement",
        lambda e: total(live(Transfer, e, status="available"), "payout_amount"),
        "money",
    ),
    Kpi("on_hold", "Bloqués conformité", lambda e: live(Transfer, e, status="on_hold").count(), tone="warn"),
    Kpi(
        "low_float",
        "Fonds de caisse sous le seuil",
        lambda e: live(Float, e, balance__lt=F("low_alert")).count(),
        tone="warn",
    ),
    Kpi("blocked", "Paiements bloqués (codes erronés)", lambda e: live(Transfer, e, blocked=True,
                                                                     status="available").count(), tone="warn"),
    Kpi("expired", "Expirés à rembourser", lambda e: live(Transfer, e, status="expired", refunded=0).count(),
        tone="warn"),
    Kpi("requests", "Approvisionnements à traiter", lambda e: live(FloatRequest, e,
                                                                   status__in=["requested", "approved"]).count()),
    Kpi("counts", "Arrêtés de caisse à valider", lambda e: live(TillCount, e, status="counted").count()),
    Kpi(
        "fx_margin",
        "Marge de change du mois",
        lambda e: total(live(Exchange, e, created_at__year=_today().year, created_at__month=_today().month), "margin"),
        "money",
    ),
)

# Indicators open the matching list (UX lot 2).
link_kpis(M, {
    "on_hold": "transfers?state=on_hold",
    "expired": "transfers?state=expired",
    "counts": "till-counts?state=counted",
})
