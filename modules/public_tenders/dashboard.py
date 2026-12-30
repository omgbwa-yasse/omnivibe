"""R01 — indicators of the module dashboard (/apps/public_tenders)."""
import datetime as dt

from django.utils import timezone

from omni.vertical import Kpi, dashboard, link_kpis, live, ratio, total

from .models import Bid, Contract, Guarantee, Notice, Piece, Statement, VaultDocument
from .services import M, setting


def _soon(e: int) -> dt.date:
    return timezone.localdate() + dt.timedelta(days=setting("alerts.days", e))


def _closing(e: int) -> int:
    return live(Bid, e, status__in=Bid.OPEN, notice__deadline__gte=timezone.now(),
                notice__deadline__date__lte=timezone.localdate() + dt.timedelta(days=7)).count()


def _success(e: int):
    won = live(Bid, e, status="won").count()
    return ratio(won, won + live(Bid, e, status="lost").count())


dashboard(
    M,
    Kpi("notices", "Avis à étudier", lambda e: live(Notice, e, status__in=("new", "followed")).count()),
    Kpi("open", "Réponses en cours", lambda e: live(Bid, e, status__in=Bid.OPEN).count()),
    Kpi("closing", "Dépôts dans les 7 jours", _closing, tone="warn"),
    Kpi("late", "Pièces en retard", lambda e: live(Piece, e, status="todo", bid__status="preparing",
                                                    due_on__lt=timezone.localdate()).count(), tone="warn"),
    Kpi("vault", "Documents à renouveler", lambda e: live(VaultDocument, e, expires_on__lte=_soon(e)).count(),
        tone="warn"),
    Kpi("submitted", "Offres déposées (TTC)", lambda e: total(live(Bid, e, status="submitted"), "total_incl"),
        kind="money"),
    Kpi("success", "Taux de réussite", _success, kind="percent"),
    Kpi("contracts", "Marchés en cours (TTC)", lambda e: total(live(Contract, e, status__in=(
        "awarded", "running", "suspended")), "current_amount"), kind="money"),
    Kpi("unpaid", "Décomptes à encaisser", lambda e: total(live(Statement, e, status__in=("sent", "approved")), "net"),
        kind="money"),
    Kpi("bonds", "Cautions engagées", lambda e: total(live(Guarantee, e, status__in=("issued", "delivered")), "amount"),
        kind="money"),
)
link_kpis(M, {"notices": "notices", "open": "bids", "closing": "bids", "late": "pieces?state=todo",
              "vault": "vault", "submitted": "bids?state=submitted", "contracts": "contracts",
              "unpaid": "statements", "bonds": "guarantees"})
