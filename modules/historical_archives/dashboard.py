"""R — indicators of the module dashboard (/apps/historical_archives). Labels shown in French."""

import datetime as dt

from django.utils import timezone

from omni.vertical import Kpi, dashboard, live, total

from .models import Accession, Carrier, DescriptionUnit, DigitalObject, EnvironmentReading, ReadingRequest, TransferSlip

M = "historical_archives"


def _at_risk(e: int) -> int:
    from .services import carriers_at_risk
    return len(carriers_at_risk(e))


dashboard(
    M,
    Kpi("linear_m", "Métrage linéaire traité", lambda e: total(live(Accession, e, status="processed"),
                                                              "extent_linear_m"), "number", "Mètres linéaires"),
    Kpi("units", "Unités décrites", lambda e: live(DescriptionUnit, e).count()),
    Kpi("published", "Unités publiées", lambda e: live(DescriptionUnit, e, status="published").count(),
        tone="good"),
    Kpi("slips", "Versements à traiter",
        lambda e: live(TransferSlip, e, status__in=["proposed", "received", "checked", "accepted"]).count()),
    Kpi("to_extract", "Supports à extraire",
        lambda e: live(Carrier, e, extraction__in=["todo", "failed"]).count(), "number",
        "CD, DVD, bandes, disquettes dont le contenu n'est pas encore copié", "warn"),
    Kpi("at_risk", "Supports à risque", _at_risk, "number", "Durée de vie, lecteur absent, état", "warn"),
    Kpi("fixity_ko", "Fichiers altérés", lambda e: live(DigitalObject, e, fixity_ok=False).count(), tone="warn"),
    Kpi("in_reading", "Documents en salle de lecture",
        lambda e: live(ReadingRequest, e, status="delivered").count()),
    Kpi("requests_today", "Demandes du jour",
        lambda e: live(ReadingRequest, e, wanted_on=timezone.localdate()).count()),
    Kpi("climate", "Alertes climatiques (7 j)",
        lambda e: EnvironmentReading.objects.filter(
            entity_id=e, out_of_range=True,
            measured_at__gte=timezone.now() - dt.timedelta(days=7)).count(), tone="warn"),
)
