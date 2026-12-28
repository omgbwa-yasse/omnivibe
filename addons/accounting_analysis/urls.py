import datetime as dt

from django.http import JsonResponse
from django.urls import path

from omni.api import _auth
from omni.vertical import VResource, _error, side_menu

from . import services as s
from .models import BalanceImport, BalanceImportLine

M = "accounting_analysis"
imports = VResource(
    model=BalanceImport,
    endpoint=f"{M}/imports",
    module=M,
    label="Balances importées",
    group="Analyse",
    fields=["id", "entity_id", "name", "period_end", "currency", "notes"],
    writable=["name", "period_end", "currency", "notes"],
    filters=set(),
    ordering="-period_end",
    actions={"load": s.import_lines, "analysis": s.import_analysis},
    action_perms=(),
)  # load: change right of the import; analysis: view right
lines = VResource(
    model=BalanceImportLine,
    endpoint=f"{M}/import-lines",
    module=M,
    label="Lignes de balance",
    group="Analyse",
    fields=[
        "id",
        "entity_id",
        "balance_id",
        "account",
        "label",
        "debit",
        "credit",
        "previous_debit",
        "previous_credit",
    ],
    writable=["balance_id", "account", "label", "debit", "credit", "previous_debit", "previous_credit"],
    filters={"account"},
    ordering="account",
)


def ledger_analysis(request):
    """GET /api/v1/accounting_analysis/ledger?entity=&start=&end=&compare=1 — SIG and ratios of the books."""
    if denied := _auth(request):
        return denied
    try:
        today = dt.date.today()
        start = dt.date.fromisoformat(request.GET.get("start") or f"{today.year}-01-01")
        end = dt.date.fromisoformat(request.GET.get("end") or today.isoformat())
        return JsonResponse(
            s.analyse_ledger(
                actor=request.user,
                entity_id=int(request.GET["entity"]),
                start=start,
                end=end,
                compare=request.GET.get("compare", "1") == "1",
            )
        )
    except (KeyError, ValueError):
        return JsonResponse({"message": "entity, start and end are required"}, status=400)
    except Exception as exc:  # noqa: BLE001 — business and permission errors in the common format
        return _error(exc)


urlpatterns = [path(f"{M}/ledger", ledger_analysis), *imports.urls(), *lines.urls()]

from . import dashboard  # noqa: E402,F401

side_menu(M, "imports")
