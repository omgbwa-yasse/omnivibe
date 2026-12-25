"""Indicators of the training centre dashboard (/apps/training_center)."""
from django.utils import timezone

from omni.vertical import Kpi, dashboard, ratio

from .models import Certificate, Registration, TrainingSession

S, R = TrainingSession.State, Registration.State


def _done(e):
    return Registration.objects.filter(entity_id=e, state__in=[R.COMPLETED, R.FAILED])


dashboard(
    "training_center",
    Kpi("upcoming", "Sessions à venir", lambda e: TrainingSession.objects.filter(
        entity_id=e, state__in=[S.PLANNED, S.OPEN], start_date__gte=timezone.localdate()).count()),
    Kpi("running", "Sessions en cours", lambda e: TrainingSession.objects.filter(entity_id=e, state=S.RUNNING).count()),
    Kpi("confirmed", "Inscriptions confirmées", lambda e: Registration.objects.filter(
        entity_id=e, state=R.CONFIRMED).count()),
    Kpi("waiting", "En liste d'attente", lambda e: Registration.objects.filter(entity_id=e, state=R.WAITING).count(),
        tone="warn"),
    Kpi("success", "Taux de certification", lambda e: ratio(_done(e).filter(state=R.COMPLETED).count(),
                                                             _done(e).count()), kind="percent"),
    Kpi("certificates", "Attestations délivrées cette année", lambda e: Certificate.objects.filter(
        entity_id=e, issued_on__year=timezone.localdate().year).count()),
)
