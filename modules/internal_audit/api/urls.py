from django.urls import path
from rest_framework.routers import SimpleRouter

from . import addons, views

router = SimpleRouter(trailing_slash=False)
router.register("internal-audit/audits", views.AuditViewSet, basename="internal-audit-audit")

urlpatterns = [
    path("internal-audit/references", views.ReferenceView.as_view(), name="internal-audit-references"),
    path("internal-audit/references/<str:kind>", views.ReferenceSaveView.as_view(), name="internal-audit-ref-save"),
    path("internal-audit/plans", views.PlanView.as_view(), name="internal-audit-plans"),
    path("internal-audit/plans/<uuid:pk>/approve", views.PlanApproveView.as_view(), name="internal-audit-approve"),
    path("internal-audit/actions", views.ActionListView.as_view(), name="internal-audit-actions"),
    path("internal-audit/actions/<uuid:pk>/<str:step>", views.ActionStepView.as_view(), name="internal-audit-step"),
    path("internal-audit/reports/<str:code>", views.ReportView.as_view(), name="internal-audit-report"),
    # add-ons
    path("internal-audit/audits/<uuid:pk>/documents", addons.DocumentsView.as_view(), name="internal-audit-docs"),
    path("internal-audit/documents/<uuid:pk>", addons.DocumentView.as_view(), name="internal-audit-doc"),
    path("internal-audit/audits/<uuid:pk>/time", addons.TimeView.as_view(), name="internal-audit-time"),
    path("internal-audit/audits/<uuid:pk>/budget", addons.BudgetView.as_view(), name="internal-audit-budget"),
    path("internal-audit/risks", addons.RisksView.as_view(), name="internal-audit-risks"),
    path("internal-audit/risks/<uuid:pk>", addons.RiskView.as_view(), name="internal-audit-risk"),
    path("internal-audit/committee", addons.CommitteeView.as_view(), name="internal-audit-committee"),
    path("internal-audit/committee/<uuid:pk>", addons.MeetingView.as_view(), name="internal-audit-meeting"),
    path("internal-audit/committee/<uuid:pk>/<str:op>", addons.MeetingView.as_view(), name="internal-audit-hold"),
    *router.urls,
]
