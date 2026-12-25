"""R — business indicators of the module dashboard (/apps/museum). Labels shown in French."""

from django.utils import timezone

from omni.vertical import Kpi, dashboard, live, ratio, total

from .models import ConditionCheck, Exhibition, Loan, MuseumObject

M = "museum"


def _today():
    return timezone.localdate()


def _located(e):
    objs = live(MuseumObject, e).exclude(status="deaccessioned")
    return ratio(objs.filter(location__isnull=False).count(), objs.count())


dashboard(
    M,
    Kpi(
        "collection",
        "Objets inventoriés",
        lambda e: live(MuseumObject, e, status__in=["accessioned", "loaned_out"]).count(),
    ),
    Kpi(
        "to_accession", "Entrées à inventorier", lambda e: live(MuseumObject, e, status="entered").count(), tone="warn"
    ),
    Kpi("located", "Objets localisés", _located, "percent", "Objets avec un emplacement / objets de la collection"),
    Kpi(
        "insured",
        "Valeur d'assurance",
        lambda e: total(live(MuseumObject, e).exclude(status="deaccessioned"), "insured_value"),
        "money",
    ),
    Kpi("loans", "Prêts actifs", lambda e: live(Loan, e, status="active").count()),
    Kpi(
        "treatments",
        "Traitements à prévoir",
        lambda e: live(ConditionCheck, e, treatment_needed=True).count(),
        tone="warn",
    ),
    Kpi(
        "exhibitions",
        "Expositions en cours",
        lambda e: live(Exhibition, e, start__lte=_today(), end__gte=_today()).count(),
    ),
)
