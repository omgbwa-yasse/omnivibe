"""Indicators of the portal back office (/apps/historical_archives_portal)."""

import datetime as dt

from django.utils import timezone

from omni.vertical import Kpi, dashboard, live

from .models import PortalAccount, PortalRequest, SearchLog

M = "historical_archives_portal"


def _week(e):
    return SearchLog.objects.filter(entity_id=e, searched_at__gte=timezone.now() - dt.timedelta(days=7))


dashboard(
    M,
    Kpi("to_validate", "Inscriptions à valider", lambda e: live(PortalAccount, e, status="pending").count(),
        tone="warn"),
    Kpi("first_visit", "Premières visites attendues", lambda e: live(PortalAccount, e, status="validated").count()),
    Kpi("readers", "Lecteurs en ligne actifs", lambda e: live(PortalAccount, e, status="active").count(),
        tone="good"),
    Kpi("requests", "Demandes en ligne à traiter", lambda e: live(PortalRequest, e, status="submitted").count(),
        tone="warn"),
    Kpi("derogations", "Dérogations demandées",
        lambda e: live(PortalRequest, e, status="submitted", kind="derogation").count()),
    Kpi("searches", "Recherches (7 jours)", lambda e: _week(e).count()),
    Kpi("no_result", "Recherches sans résultat (7 jours)", lambda e: _week(e).filter(results=0).count(),
        "number", "Termes à ajouter au thésaurus ou à l'indexation", "warn"),
)
