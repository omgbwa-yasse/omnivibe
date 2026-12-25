"""API of the AML pack. Reads need view rights; alerts change only through their actions;
operations are recorded only by `check_operation` (never through the API)."""
from django.urls import path

from omni.guarded import guarded as _guarded, schema_urls
from omni.sector import _action_view

from . import services as s
from .models import Alert, CountryRisk, CustomerDueDiligence, DeclarationBatch, Operation, Watchlist, WatchlistEntry

P = "compliance_aml"


def guarded(model, read_perm, write_perm=None, deletable=False):
    return _guarded(model, P, read_perm, write_perm, deletable=deletable)


resources = [
    guarded(Watchlist, f"{P}.view_watchlist", f"{P}.manage_watchlist"),
    guarded(WatchlistEntry, f"{P}.view_watchlist", f"{P}.manage_watchlist", deletable=True),
    guarded(CustomerDueDiligence, f"{P}.view_watchlist", f"{P}.manage_customer"),
    guarded(Operation, f"{P}.view_alert"),
    guarded(Alert, f"{P}.view_alert"),
    guarded(CountryRisk, f"{P}.view_watchlist", f"{P}.manage_watchlist", deletable=True),
    guarded(DeclarationBatch, f"{P}.view_alert", f"{P}.report_alert"),
]

ACTIONS = [(Alert, "review", s.start_review, f"{P}.review_alert"), (Alert, "report", s.report, f"{P}.report_alert"),
           (Alert, "dismiss", s.dismiss, f"{P}.report_alert"),
           (CustomerDueDiligence, "rate", s.rate_customer, f"{P}.manage_customer"),
           (DeclarationBatch, "prepare", s.prepare_batch, f"{P}.report_alert"),
           (DeclarationBatch, "submit", s.submit_batch, f"{P}.report_alert")]
urlpatterns = schema_urls(P, "pack_compliance_aml", resources, ACTIONS, {
    "view": [f"{P}.view_alert", f"{P}.view_watchlist"],
    "manage": [f"{P}.manage_watchlist", f"{P}.manage_customer"],
    "operate": [f"{P}.review_alert", f"{P}.report_alert"],
}) + [u for r in resources for u in r.urls()] + [
    path(f"{P}/alerts/<int:pk>/review", _action_view(Alert, s.start_review, f"{P}.review_alert")),
    path(f"{P}/alerts/<int:pk>/report", _action_view(Alert, s.report, f"{P}.report_alert")),
    path(f"{P}/alerts/<int:pk>/dismiss", _action_view(Alert, s.dismiss, f"{P}.report_alert")),
    path(f"{P}/customer-due-diligences/<int:pk>/rate", _action_view(CustomerDueDiligence, s.rate_customer,
                                                                    f"{P}.manage_customer")),
    path(f"{P}/declaration-batches/<int:pk>/prepare", _action_view(DeclarationBatch, s.prepare_batch,
                                                                   f"{P}.report_alert")),
    path(f"{P}/declaration-batches/<int:pk>/submit", _action_view(DeclarationBatch, s.submit_batch,
                                                                  f"{P}.report_alert")),
]

