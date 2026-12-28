"""R — indicators of /apps/accounting_sycebnl."""

from django.db.models import F, Sum

from omni.vertical import Kpi, dashboard, live, total

from .models import Grant

M = "accounting_sycebnl"


def _left(e):
    qs = live(Grant, e, status="active")
    return qs.aggregate(s=Sum(F("received") - F("used")))["s"] or 0


dashboard(
    M,
    Kpi("active", "Subventions en cours", lambda e: live(Grant, e, status="active").count()),
    Kpi("granted", "Montant accordé", lambda e: total(live(Grant, e, status="active"), "amount"), "money"),
    Kpi("left", "Fonds dédiés à employer", _left, "money", "Reçu − employé, subventions en cours"),
)
