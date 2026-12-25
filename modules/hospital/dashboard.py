"""Business indicators of the module dashboard (/apps/hospital). Labels shown in French."""
from django.utils import timezone

from omni.vertical import Kpi, dashboard, live, total

from .models import Admission, Bed, Encounter

M = "hospital"


def _today():
    return timezone.localdate()


dashboard(
    M,
    Kpi("consultations_today", "Consultations du jour", lambda e: live(Encounter, e, date=_today()).count()),
    Kpi("open_encounters", "Consultations en cours", lambda e: live(Encounter, e, status="open").count()),
    Kpi("inpatients", "Patients hospitalisés", lambda e: live(Admission, e, status="admitted").count()),
    Kpi("free_beds", "Lits libres", lambda e: live(Bed, e, status="available").count(), tone="good"),
    Kpi("beds_cleaning", "Lits à nettoyer", lambda e: live(Bed, e, status="cleaning").count(), tone="warn"),
    Kpi("to_bill", "Séjours et consultations à facturer",
        lambda e: live(Encounter, e, status="closed").count() + live(Admission, e, status="discharged").count(),
        tone="warn"),
    Kpi("revenue_month", "Facturé ce mois",
        lambda e: total(live(Encounter, e, status="billed", date__year=_today().year, date__month=_today().month),
                        "total"), "money", "Consultations facturées ce mois-ci", "good"),
)
