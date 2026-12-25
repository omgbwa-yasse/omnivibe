"""R — business indicators of the module dashboard (/apps/garage). Labels shown in French."""

from django.utils import timezone

from omni.vertical import Kpi, dashboard, live, total

from .models import Booking, CourtesyLoan, PartRequest, Quote, RepairOrder, ServiceReminder, TimeEntry, Vehicle

M = "garage"
OPEN = ["draft", "quoted", "approved", "in_progress", "waiting_parts", "done"]


def _today():
    return timezone.localdate()


dashboard(
    M,
    Kpi("in_workshop", "Véhicules à l'atelier", lambda e: live(RepairOrder, e, status__in=OPEN).count()),
    Kpi("late", "Promesses dépassées",
        lambda e: live(RepairOrder, e, status__in=OPEN, promised_on__lt=_today()).count(), tone="warn"),
    Kpi("to_approve", "Devis en attente d'accord", lambda e: live(Quote, e, status="sent").count()),
    Kpi("waiting_parts", "En attente de pièces", lambda e: live(RepairOrder, e, status="waiting_parts").count(),
        "number", "Ordres bloqués par une pièce commandée", "warn"),
    Kpi("to_deliver", "Prêts à livrer", lambda e: live(RepairOrder, e, status="done").count()),
    Kpi("clocked", "Mécaniciens pointés", lambda e: TimeEntry.objects.filter(entity_id=e, ended_at=None).count()),
    Kpi("bookings_today", "Rendez-vous du jour",
        lambda e: live(Booking, e, status="booked", start__date=_today()).count()),
    Kpi("parts_ordered", "Pièces commandées",
        lambda e: live(PartRequest, e, status__in=["requested", "ordered"]).count()),
    Kpi("courtesy_out", "Véhicules de courtoisie sortis", lambda e: live(CourtesyLoan, e, status="out").count()),
    Kpi("revenue_month", "Chiffre du mois",
        lambda e: total(live(RepairOrder, e, status="delivered", delivered_at__year=_today().year,
                             delivered_at__month=_today().month), "total"),
        "money", "Ordres livrés ce mois-ci", "good"),
    Kpi("reminders", "Rappels d'entretien à envoyer", lambda e: live(ServiceReminder, e, status="pending").count()),
    Kpi("service_due", "Entretiens échus", lambda e: live(Vehicle, e, next_service_date__lte=_today()).count()),
)
