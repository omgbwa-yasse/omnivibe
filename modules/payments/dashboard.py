"""R — business indicators of module 28 (R01–R05). Labels shown in French."""

from django.utils import timezone

from omni.vertical import Kpi, dashboard, link_kpis, live, total

from .models import Payment, PaymentBatch

M = "payments"


def _today():
    return timezone.localdate()


dashboard(
    M,
    Kpi("pending", "Paiements à confirmer", lambda e: live(Payment, e, status="pending").count(), tone="warn"),
    Kpi("in_today", "Encaissé aujourd'hui",
        lambda e: total(live(Payment, e, direction="in", status="confirmed", date=_today()), "amount"), "money",
        tone="good"),
    Kpi("out_today", "Décaissé aujourd'hui",
        lambda e: total(live(Payment, e, direction="out", status="confirmed", date=_today()), "amount"), "money"),
    Kpi("refunded", "Remboursé (mois)",
        lambda e: total(live(Payment, e, date__gte=_today().replace(day=1)), "refunded_amount"), "money"),
    Kpi("batches", "Lots en préparation", lambda e: live(PaymentBatch, e, status="draft").count()),
)

# Indicators open the matching list (UX lot 2).
link_kpis(M, {
    "pending": "payments?state=pending",
})
