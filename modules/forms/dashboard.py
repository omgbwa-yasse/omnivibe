"""R01 — indicators of /apps/forms."""

import datetime as dt

from django.utils import timezone

from omni.vertical import Kpi, dashboard, live

from .models import Form, Submission

M = "forms"


def _week():
    return timezone.now() - dt.timedelta(days=7)


dashboard(
    M,
    Kpi(
        "to_handle", "Réponses à traiter", lambda e: live(Submission, e, status__in=["received", "in_progress"]).count()
    ),
    Kpi(
        "week",
        "Réponses sur 7 jours",
        lambda e: live(Submission, e, created_at__gte=_week()).exclude(status="spam").count(),
    ),
    Kpi(
        "spam", "Indésirables (7 jours)", lambda e: live(Submission, e, status="spam", created_at__gte=_week()).count()
    ),
    Kpi("published", "Formulaires en ligne", lambda e: live(Form, e, status="published").count()),
)
