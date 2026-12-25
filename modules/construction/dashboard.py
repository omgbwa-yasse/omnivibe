"""R — business indicators of the module dashboard (/apps/construction). Labels shown in French."""

from django.utils import timezone

from omni.vertical import Kpi, dashboard, live, ratio, total

from .models import ProgressStatement, Site, Subcontract

M = "construction"


def _today():
    return timezone.localdate()


def _progress(e):
    sites = live(Site, e, status__in=["in_progress", "suspended"])
    done = sum(
        (
            s.statements.filter(status__in=["validated", "invoiced"])
            .order_by("-period_end")
            .values_list("cumulative", flat=True)
            .first()
            or 0
        )
        for s in sites
    )
    return ratio(done, total(sites, "contract_amount"))


dashboard(
    M,
    Kpi("sites_running", "Chantiers en cours", lambda e: live(Site, e, status="in_progress").count()),
    Kpi(
        "order_book",
        "Carnet de commandes",
        lambda e: total(live(Site, e, status__in=["planned", "in_progress", "suspended"]), "contract_amount"),
        "money",
        "Montant des marchés non réceptionnés",
    ),
    Kpi("progress", "Avancement facturable", _progress, "percent", "Cumul des situations validées / marchés en cours"),
    Kpi(
        "retentions",
        "Retenues de garantie",
        lambda e: total(live(ProgressStatement, e, status="invoiced"), "retention"),
        "money",
        "Retenues sur situations facturées",
    ),
    Kpi(
        "subcontracted",
        "Sous-traitance engagée",
        lambda e: total(live(Subcontract, e, status="active"), "amount"),
        "money",
    ),
    Kpi(
        "to_validate", "Situations à valider", lambda e: live(ProgressStatement, e, status="draft").count(), tone="warn"
    ),
)
