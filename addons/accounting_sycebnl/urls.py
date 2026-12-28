import datetime as dt

from django.http import JsonResponse
from django.urls import path

from omni.api import _auth
from omni.core.permissions import ensure_perm
from omni.vertical import VResource, _error, side_menu

from . import services as s
from .models import CashCategory, CashEntry, Grant, GrantMovement
from .workflows import grant_flow

M = "accounting_sycebnl"
R = []


def res(**kw):
    kw.setdefault("filters", set())
    R.append(VResource(module=M, **kw))


res(
    model=CashCategory,
    endpoint=f"{M}/cash-categories",
    label="Rubriques de trésorerie",
    fields=["id", "entity_id", "code", "name", "kind", "account_code", "order", "is_active"],
    writable=["code", "name", "kind", "account_code", "order", "is_active"],
    filters={"kind"},
    ordering="order",
)
res(
    model=Grant,
    endpoint=f"{M}/grants",
    label="Subventions et fonds dédiés",
    group="Fonds dédiés",
    workflow=grant_flow,
    fields=[
        "id",
        "entity_id",
        "code",
        "name",
        "donor_id",
        "kind",
        "amount",
        "currency",
        "start",
        "end",
        "received",
        "used",
        "report_due",
        "status",
        "status_reason",
    ],
    writable=["code", "name", "donor_id", "kind", "amount", "currency", "start", "end", "report_due"],
    filters={"code", "kind"},
    ordering="code",
    actions={"report": s.grant_report},
)
res(
    model=GrantMovement,
    endpoint=f"{M}/grant-movements",
    label="Versements et emplois",
    group="Fonds dédiés",
    validate=s.validate_movement,
    fields=["id", "entity_id", "grant_id", "kind", "date", "amount", "label", "budget_line", "reference"],
    writable=["grant_id", "kind", "date", "amount", "label", "budget_line", "reference"],
    filters={"kind"},
    ordering="-date",
)
res(
    model=CashEntry,
    endpoint=f"{M}/cash-book",
    label="Livre de trésorerie (SMT)",
    group="Système minimal",
    validate=s.validate_cash,
    fields=["id", "entity_id", "number", "date", "category_id", "label", "amount", "means", "grant_id", "reference"],
    writable=["date", "category_id", "label", "amount", "means", "grant_id", "reference"],
    filters={"means"},
    ordering="-date",
)


def _report(request, fn):
    if denied := _auth(request):
        return denied
    try:
        eid = int(request.GET["entity"])
        today = dt.date.today()
        start = dt.date.fromisoformat(request.GET.get("start") or f"{today.year}-01-01")
        end = dt.date.fromisoformat(request.GET.get("end") or today.isoformat())
        return JsonResponse(fn(request.user, eid, start, end))
    except (KeyError, ValueError):
        return JsonResponse({"message": "entity is required"}, status=400)
    except Exception as exc:  # noqa: BLE001
        return _error(exc)


def _smt(user, eid, start, end):
    ensure_perm(user, f"{M}.view_cashentry", entity_id=eid)
    return s.smt_statement(entity_id=eid, start=start, end=end)


def _funds(user, eid, start, end):
    ensure_perm(user, f"{M}.view_grant", entity_id=eid)
    return s.dedicated_funds(entity_id=eid, on=end)


urlpatterns = [
    path(f"{M}/smt-statement", lambda r: _report(r, _smt)),
    path(f"{M}/dedicated-funds", lambda r: _report(r, _funds)),
    path(
        f"{M}/resources-uses",
        lambda r: _report(r, lambda u, e, a, b: s.resources_and_uses(actor=u, entity_id=e, start=a, end=b)),
    ),
    *[u for r in R for u in r.urls()],
]

from . import dashboard  # noqa: E402,F401

side_menu(M, "grants", "cash-book")
