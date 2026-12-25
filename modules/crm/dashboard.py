"""R — indicators of the CRM home (/apps/crm). Labels shown in French."""

import datetime as dt

from django.utils import timezone

from omni.vertical import Kpi, dashboard, link_kpis, live, ratio, total

from . import services as s
from .models import Activity, DuplicateCandidate, Lead, Opportunity, SalesTarget

M = "crm"


def _today():
    return timezone.localdate()


def _target_rate(e):
    t = SalesTarget.objects.filter(entity_id=e, year=_today().year, month=_today().month)
    return ratio(total(t, "achieved"), total(t, "amount"))


dashboard(
    M,
    Kpi("new_leads", "Pistes à traiter", lambda e: live(Lead, e, status="new").count()),
    Kpi("hot_leads", "Pistes chaudes", lambda e: live(Lead, e, status__in=s.OPEN_LEAD, rating="hot").count(),
        tone="good"),
    Kpi("duplicates", "Doublons à vérifier", lambda e: DuplicateCandidate.objects.filter(
        entity_id=e, status="open").count(), tone="warn"),
    Kpi("open_opps", "Opportunités en cours", lambda e: live(Opportunity, e, status="open").count()),
    Kpi("pipeline", "Pipeline", lambda e: total(live(Opportunity, e, status="open"), "amount"), "money"),
    Kpi("weighted", "Pipeline pondéré", lambda e: total(live(Opportunity, e, status="open"), "weighted_amount"),
        "money", "Montant × probabilité de l'étape"),
    Kpi("stalled", "Affaires bloquées", lambda e: live(Opportunity, e, status="open", is_stalled=True).count(),
        "number", "Sans changement d'étape depuis le délai de l'étape", "warn"),
    Kpi("won_month", "Gagné ce mois", lambda e: total(live(
        Opportunity, e, status="won", closed_on__gte=_today().replace(day=1)), "amount"), "money", "", "good"),
    Kpi("win_rate", "Taux de transformation (90 j)", lambda e: s.win_rate(e), "percent",
        "Gagnées / (gagnées + perdues) clôturées sur 90 jours"),
    Kpi("target", "Objectif du mois atteint", _target_rate, "percent"),
    Kpi("overdue", "Activités en retard", lambda e: live(Activity, e, status="planned",
                                                         due_on__lt=_today()).count(), tone="warn"),
    Kpi("today", "Activités du jour", lambda e: live(Activity, e, status="planned", due_on=_today()).count()),
    Kpi("closing_soon", "Clôtures prévues sous 30 j", lambda e: live(
        Opportunity, e, status="open", expected_close__lte=_today() + dt.timedelta(days=30)).count()),
)

link_kpis(M, {
    "new_leads": "leads?status=new", "hot_leads": "leads?rating=hot", "duplicates": "duplicates?status=open",
    "open_opps": "opportunities?status=open", "stalled": "opportunities?is_stalled=true",
    "won_month": "opportunities?status=won", "overdue": "activities?status=planned",
    "today": "activities?status=planned",
})
