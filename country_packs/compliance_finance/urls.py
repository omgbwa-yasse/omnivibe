from django.urls import path

from omni.guarded import guarded, schema_urls
from omni.sector import _action_view

from . import services as s
from .models import LoanClass, PrudentialLine, PrudentialNorm, PrudentialReport, UsuryRate

P = "compliance_finance"
loan_classes = guarded(LoanClass, P, f"{P}.view_loanclass", f"{P}.change_loanclass", endpoint=f"{P}/loan-classes")
usury = guarded(UsuryRate, P, f"{P}.view_usuryrate", f"{P}.change_usuryrate", endpoint=f"{P}/usury-rates")
norms = guarded(PrudentialNorm, P, f"{P}.view_prudentialnorm", f"{P}.change_prudentialnorm",
                endpoint=f"{P}/prudential-norms")
reports = guarded(PrudentialReport, P, f"{P}.view_prudentialreport", f"{P}.change_prudentialreport",
                  endpoint=f"{P}/prudential-reports")
lines = guarded(PrudentialLine, P, f"{P}.view_prudentialreport", endpoint=f"{P}/prudential-lines")
resources = [loan_classes, usury, norms, reports, lines]
ACTIONS = [(PrudentialReport, "compute", s.compute_report, f"{P}.change_prudentialreport"),
           (PrudentialReport, "validate", s.validate_report, f"{P}.validate_prudentialreport"),
           (PrudentialReport, "file", s.file_report, f"{P}.validate_prudentialreport")]
urlpatterns = schema_urls(P, "pack_compliance_finance", resources, ACTIONS, {
    "view": [f"{P}.view_loanclass", f"{P}.view_prudentialreport"],
    "manage": [f"{P}.change_loanclass", f"{P}.change_usuryrate", f"{P}.change_prudentialnorm"],
    "operate": [f"{P}.change_prudentialreport", f"{P}.validate_prudentialreport"],
}) + [u for r in resources for u in r.urls()] + [
    path(f"{P}/prudential-reports/<int:pk>/{name}", _action_view(PrudentialReport, fn, perm))
    for _m, name, fn, perm in ACTIONS
]
