"""R — indicators of the Communication home (/apps/communication). Labels shown in French."""

import datetime as dt

from django.db.models import Avg
from django.utils import timezone

from omni.vertical import Kpi, dashboard, link_kpis, live, ratio

from .models import Announcement, Conversation, MediaCoverage, PlanAction, PressRelease

M = "communication"


def _first_response_minutes(e):
    rows = live(Conversation, e, first_response_at__isnull=False,
                created_at__gte=timezone.now() - dt.timedelta(days=30)).values_list("created_at", "first_response_at")
    mins = [(b - a).total_seconds() / 60 for a, b in rows]
    return round(sum(mins) / len(mins)) if mins else 0


def _csat(e):
    avg = live(Conversation, e, satisfaction__isnull=False).aggregate(a=Avg("satisfaction"))["a"]
    return ratio(avg or 0, 5)


dashboard(
    M,
    Kpi("open", "Conversations ouvertes", lambda e: live(Conversation, e, status="open").count()),
    Kpi("unassigned", "Sans agent", lambda e: live(Conversation, e, status="open", assignee=None).count(),
        tone="warn"),
    Kpi("late", "Réponses en retard", lambda e: live(Conversation, e, status="open", is_overdue=True).count(),
        "number", "Premier délai de réponse dépassé", "warn"),
    Kpi("waiting", "En attente du client", lambda e: live(Conversation, e, status="pending").count()),
    Kpi("frt", "Délai moyen de première réponse (min, 30 j)", _first_response_minutes),
    Kpi("csat", "Satisfaction client", _csat, "percent", "Moyenne des notes sur 5, en %", "good"),
    Kpi("press_review", "Communiqués à valider", lambda e: live(PressRelease, e, status="in_review").count(),
        tone="warn"),
    Kpi("coverage_month", "Retombées presse du mois", lambda e: live(
        MediaCoverage, e, published_on__gte=timezone.localdate().replace(day=1)).count(), tone="good"),
    Kpi("announcements", "Annonces publiées", lambda e: live(Announcement, e, status="published").count()),
    Kpi("plan_late", "Actions du plan en retard", lambda e: live(
        PlanAction, e, state__in=["todo", "doing"], due_on__lt=timezone.localdate()).count(), tone="warn"),
)

link_kpis(M, {"open": "conversations?status=open", "late": "conversations?is_overdue=true",
              "waiting": "conversations?status=pending", "press_review": "press-releases?status=in_review",
              "unassigned": "conversations?status=open", "plan_late": "plan-actions?state=todo"})
