# Mounted under /api/v1/ by omni/urls.py.
from django.urls import path, re_path

from . import api

U = "[0-9a-f-]{36}"

urlpatterns = [
    path("accounting/setup", api.setup),
    path("accounting/install", api.install),
    path("accounting/accounts", api.accounts),
    path("accounting/accounts/<uuid:pk>", api.account_detail),
    path("accounting/accounts/<uuid:pk>/auto-reconcile", api.auto_reconcile),
    path("accounting/journals", api.journals),
    path("accounting/journals/<uuid:pk>", api.journal_detail),
    path("accounting/fiscal-years", api.fiscal_years),
    path("accounting/fiscal-years/<uuid:pk>/close", api.fiscal_year_close),
    re_path(r"^accounting/periods/(?P<pk>\d+)/(?P<action>close|reopen)$", api.period_action),
    path("accounting/rates", api.rates),
    path("accounting/revalue", api.revalue),
    path("accounting/entries", api.entries),
    path("accounting/entries/<uuid:pk>", api.entry_detail),
    re_path(rf"^accounting/entries/(?P<pk>{U})/(?P<action>post|reverse)$", api.entry_action),
    path("accounting/reconcile", api.reconcile),
    path("accounting/reconciliations/<int:pk>", api.reconciliation_detail),
    re_path(r"^accounting/reports/(?P<name>trial-balance|general-ledger|balance-sheet|income-statement|partners"
            r"|taxes)$", api.report),
    path("accounting/export.csv", api.export),
]
