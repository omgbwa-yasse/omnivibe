"""R — business indicators of the module dashboard (/apps/library). Labels shown in French."""

from django.utils import timezone

from omni.vertical import Kpi, dashboard, live, total

from .models import Fine, Hold, Item, Loan, Patron, Record

M = "library"


def _today():
    return timezone.localdate()


dashboard(
    M,
    Kpi("records", "Notices", lambda e: live(Record, e).count()),
    Kpi("items", "Exemplaires", lambda e: live(Item, e).exclude(status="withdrawn").count()),
    Kpi("on_loan", "Prêts en cours", lambda e: live(Loan, e, returned_on__isnull=True).count()),
    Kpi(
        "overdue",
        "Prêts en retard",
        lambda e: live(Loan, e, returned_on__isnull=True, due_on__lt=_today()).count(),
        tone="warn",
    ),
    Kpi("holds", "Réservations à servir", lambda e: live(Hold, e, status__in=["waiting", "ready"]).count()),
    Kpi("patrons", "Lecteurs inscrits", lambda e: live(Patron, e, expires_on__gte=_today()).count()),
    Kpi(
        "fines",
        "Amendes à encaisser",
        lambda e: total(live(Fine, e), "amount") - total(live(Fine, e), "paid"),
        "money",
        tone="warn",
    ),
)
