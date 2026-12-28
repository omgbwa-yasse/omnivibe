"""R — indicators of /apps/accounting_analysis."""

from omni.vertical import Kpi, dashboard, live

from .models import BalanceImport

M = "accounting_analysis"

dashboard(M, Kpi("imports", "Balances importées", lambda e: live(BalanceImport, e).count()))
