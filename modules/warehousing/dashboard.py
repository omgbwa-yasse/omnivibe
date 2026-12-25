"""R — business indicators of the module dashboard (/apps/warehousing). Labels shown in French."""

import datetime as dt

from django.utils import timezone

from omni.vertical import Kpi, dashboard, live, ratio, total

from .models import Discrepancy, Location, Order, PickTask, PutawayTask, Receipt, StockUnit, StorageAgreement

M = "warehousing"


def _today():
    return timezone.localdate()


def _fill(e):
    locs = live(Location, e, blocked=False)
    used = live(StockUnit, e, quantity__gt=0).values("location").distinct().count()
    return ratio(used, locs.count())


dashboard(
    M,
    Kpi("fill", "Taux d'occupation", _fill, "percent", "Emplacements occupés / emplacements ouverts"),
    Kpi("clients", "Contrats actifs", lambda e: live(StorageAgreement, e, status="active").count()),
    Kpi("receipts", "Réceptions attendues", lambda e: live(Receipt, e, status__in=["expected", "arrived"]).count()),
    Kpi("orders", "Commandes à préparer", lambda e: live(Order, e, status__in=["open", "allocated", "picked"]).count()),
    Kpi(
        "expiring",
        "Lots périmant sous 30 jours",
        lambda e: live(StockUnit, e, quantity__gt=0, expiry_date__lte=_today() + dt.timedelta(days=30)).count(),
        tone="warn",
    ),
    Kpi("units", "Quantité stockée", lambda e: total(live(StockUnit, e), "quantity")),
    Kpi("putaway", "Rangements à faire", lambda e: live(PutawayTask, e, status="open").count()),
    Kpi("picks", "Lignes à prélever", lambda e: live(PickTask, e, status="open").count()),
    Kpi(
        "discrepancies",
        "Écarts de réception ouverts",
        lambda e: live(Discrepancy, e, status__in=["open", "notified"]).count(),
        tone="warn",
    ),
    Kpi(
        "held",
        "Stock en quarantaine ou bloqué",
        lambda e: live(StockUnit, e, quantity__gt=0).exclude(hold="available").count(),
        tone="warn",
    ),
)
