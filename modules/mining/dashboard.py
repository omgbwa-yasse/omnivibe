"""R — business indicators of the module dashboard (/apps/mining). Labels shown in French."""

import datetime as dt

from django.utils import timezone

from omni.vertical import Kpi, dashboard, live, ratio, total

from .models import Blast, EnvReading, Production, Ticket, Title

M = "mining"


def _today():
    return timezone.localdate()


def _cap_used(e):
    year = _today().year
    return ratio(
        total(live(Ticket, e, at__year=year), "net_t"), total(live(Title, e, valid_to__gte=_today()), "annual_cap_t")
    )


dashboard(
    M,
    Kpi(
        "production_month",
        "Production du mois (t)",
        lambda e: total(live(Production, e, date__year=_today().year, date__month=_today().month), "quantity"),
    ),
    Kpi(
        "shipped_year", "Expéditions de l'année (t)", lambda e: total(live(Ticket, e, at__year=_today().year), "net_t")
    ),
    Kpi(
        "cap", "Plafond annuel consommé", _cap_used, "percent", "Tonnes expédiées / plafond des titres valides", "warn"
    ),
    Kpi("sales_year", "Ventes de l'année", lambda e: total(live(Ticket, e, at__year=_today().year), "amount"), "money"),
    Kpi(
        "royalties",
        "Redevances de l'année",
        lambda e: total(live(Ticket, e, at__year=_today().year), "royalty"),
        "money",
    ),
    Kpi("to_reconcile", "Tirs à rapprocher", lambda e: live(Blast, e, status="fired").count(), tone="warn"),
    Kpi(
        "env",
        "Dépassements environnementaux (30 j)",
        lambda e: live(EnvReading, e, exceeds=True, at__date__gte=_today() - dt.timedelta(days=30)).count(),
        tone="warn",
    ),
    Kpi(
        "titles",
        "Titres expirant sous 90 jours",
        lambda e: live(Title, e, valid_to__gte=_today(), valid_to__lte=_today() + dt.timedelta(days=90)).count(),
        tone="warn",
    ),
)
