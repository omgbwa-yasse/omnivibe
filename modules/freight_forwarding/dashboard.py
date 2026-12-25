"""R — business indicators of the module dashboard (/apps/freight_forwarding). Labels shown in French."""

import datetime as dt

from django.utils import timezone

from omni.vertical import Kpi, dashboard, live, total

from .models import CargoClaim, Container, Declaration, Haulage, Quotation, Shipment
from .services import free_time_alerts

M = "freight_forwarding"


def _today():
    return timezone.localdate()


OPEN = ["opened", "documents", "declared", "released"]

dashboard(
    M,
    Kpi("open_files", "Dossiers en cours", lambda e: live(Shipment, e, status__in=OPEN).count()),
    Kpi(
        "arriving",
        "Arrivées sous 7 jours",
        lambda e: live(
            Shipment, e, status__in=OPEN, eta__gte=_today(), eta__lte=_today() + dt.timedelta(days=7)
        ).count(),
    ),
    Kpi("to_declare", "Déclarations à déposer", lambda e: live(Declaration, e, status="draft").count()),
    Kpi(
        "duties_due",
        "Droits et taxes à payer",
        lambda e: total(live(Declaration, e, status="assessed"), "total"),
        "money",
        "Déclarations liquidées non payées",
        "warn",
    ),
    Kpi(
        "containers_out",
        "Conteneurs non restitués",
        lambda e: live(Container, e, discharged_on__isnull=False, returned_on__isnull=True).count(),
        tone="warn",
    ),
    Kpi(
        "goods_value",
        "Valeur des marchandises en cours",
        lambda e: total(live(Shipment, e, status__in=OPEN), "goods_value"),
        "money",
    ),
    Kpi(
        "free_time_alerts",
        "Conteneurs en fin de franchise",
        lambda e: len(free_time_alerts(getattr(e, "pk", e))),
        tone="warn",
    ),
    Kpi("quotes_sent", "Cotations en attente de réponse", lambda e: live(Quotation, e, status="sent").count()),
    Kpi(
        "haulage_today",
        "Livraisons prévues aujourd'hui",
        lambda e: live(Haulage, e, status__in=["planned", "on_road"], planned_on=_today()).count(),
    ),
    Kpi(
        "claims_open",
        "Litiges ouverts",
        lambda e: live(CargoClaim, e, status__in=["open", "filed"]).count(),
        tone="warn",
    ),
    Kpi("to_invoice", "Dossiers livrés à facturer", lambda e: live(Shipment, e, status="delivered").count()),
)
