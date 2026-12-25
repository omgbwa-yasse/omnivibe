"""R — business indicators of the module dashboard (/apps/microfinance). Labels shown in French."""

import datetime as dt

from django.db.models import F
from django.utils import timezone

from omni.vertical import Kpi, dashboard, link_kpis, live, ratio, total

from .models import CashSession, Installment, Loan, Member, RecoveryAction, SavingsAccount

M = "microfinance"


def _today():
    return timezone.localdate()


def _overdue(e):
    rows = live(Installment, e, loan__status="disbursed", due_date__lt=_today())
    return total(rows, "principal") - total(rows, "paid_principal")


def _par30(e):
    """PAR 30: outstanding principal of loans with an installment late by more than 30 days / outstanding."""
    loans = live(Loan, e, status="disbursed")

    def outstanding(qs):
        inst = live(Installment, e, loan__in=qs)
        return total(inst, "principal") - total(inst, "paid_principal")

    late_ids = live(
        Installment, e, loan__in=loans, due_date__lt=_today() - dt.timedelta(days=30), paid_principal__lt=F("principal")
    ).values("loan")
    return ratio(outstanding(loans.filter(pk__in=late_ids)), outstanding(loans))


def _portfolio(e):
    inst = live(Installment, e, loan__status="disbursed")
    return total(inst, "principal") - total(inst, "paid_principal")


dashboard(
    M,
    Kpi("members", "Sociétaires actifs", lambda e: live(Member, e, status="active").count()),
    Kpi("women", "Part des femmes", lambda e: ratio(live(Member, e, status="active", gender="f").count(),
                                                   live(Member, e, status="active").count()), "percent"),
    Kpi("savings", "Encours d'épargne", lambda e: total(live(SavingsAccount, e, status="active"), "balance"), "money"),
    Kpi("portfolio", "Encours de crédit", _portfolio, "money", "Capital restant dû des prêts décaissés"),
    Kpi(
        "par30",
        "Portefeuille à risque 30 j",
        _par30,
        "percent",
        "Encours des prêts avec une échéance impayée depuis plus de 30 jours / encours",
        "warn",
    ),
    Kpi("overdue", "Capital échu impayé", _overdue, "money", tone="warn"),
    Kpi("to_approve", "Demandes à instruire", lambda e: live(Loan, e, status__in=["draft", "submitted"]).count()),
    Kpi("restructured", "Crédits restructurés", lambda e: live(Loan, e, status="disbursed",
                                                              restructured_count__gt=0).count(), tone="warn"),
    Kpi("broken", "Promesses non tenues", lambda e: live(RecoveryAction, e, promise_kept=False).count(), tone="warn"),
    Kpi("dormant", "Comptes dormants", lambda e: live(SavingsAccount, e, status="dormant").count()),
    Kpi("sessions", "Caisses à valider", lambda e: live(CashSession, e, status="closed").count()),
)

# Indicators open the matching list (UX lot 2).
link_kpis(M, {
    "members": "members?state=active",
    "savings": "savings?state=active",
    "to_approve": "loans",
    "dormant": "savings?state=dormant",
    "sessions": "cash-sessions?state=closed",
})
