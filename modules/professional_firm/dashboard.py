"""R — business indicators of the module dashboard (/apps/professional_firm). Labels shown in French."""

import datetime as dt

from django.db.models import Sum
from django.utils import timezone

from omni.vertical import Kpi, dashboard, link_kpis, live, ratio, total

from .models import Bill, Deadline, Matter, TimeEntry

M = "professional_firm"


def _today():
    return timezone.localdate()


def _realisation(e):
    entries = live(TimeEntry, e, status__in=["billed", "written_off"])
    return ratio(
        entries.filter(status="billed").aggregate(s=Sum("billed_minutes"))["s"],
        entries.aggregate(s=Sum("minutes"))["s"],
    )


dashboard(
    M,
    Kpi("open_matters", "Dossiers ouverts", lambda e: live(Matter, e, status="open").count()),
    Kpi(
        "wip",
        "Travaux en cours non facturés",
        lambda e: total(live(TimeEntry, e, status__in=["draft", "approved"], billable=True), "amount"),
        "money",
        "Temps facturables saisis, pas encore facturés",
    ),
    Kpi(
        "hours_month",
        "Heures du mois",
        lambda e: (
            (
                live(TimeEntry, e, date__year=_today().year, date__month=_today().month).aggregate(s=Sum("minutes"))[
                    "s"
                ]
                or 0
            )
            / 60
        ),
    ),
    Kpi("realisation", "Taux de réalisation", _realisation, "percent", "Minutes facturées / minutes saisies"),
    Kpi(
        "billed_year",
        "Honoraires facturés de l'année",
        lambda e: total(live(Bill, e, status="issued", period_end__year=_today().year), "fees"),
        "money",
        tone="good",
    ),
    Kpi(
        "deadlines",
        "Échéances sous 7 jours",
        lambda e: live(Deadline, e, done_on__isnull=True, due__lte=_today() + dt.timedelta(days=7)).count(),
        tone="warn",
    ),
)

# Indicators open the matching list (UX lot 2).
link_kpis(M, {
    "open_matters": "matters?state=open",
})
