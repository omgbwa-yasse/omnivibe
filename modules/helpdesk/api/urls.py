from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter(trailing_slash=False)
router.register("helpdesk/tickets", views.TicketViewSet, basename="helpdesk-ticket")
router.register("helpdesk/assets", views.AssetViewSet, basename="helpdesk-asset")
router.register("helpdesk/licenses", views.LicenseViewSet, basename="helpdesk-license")

urlpatterns = [
    path("helpdesk/references", views.ReferenceView.as_view(), name="helpdesk-references"),
    path("helpdesk/config/<str:kind>", views.ConfigView.as_view()),
    path("helpdesk/config/sla/<uuid:obj_id>", views.ConfigView.as_view(), {"kind": "sla"}),
    path("helpdesk/config/<str:kind>/<int:obj_id>/<str:op>", views.ConfigView.as_view()),
    path("helpdesk/reports/<str:code>", views.ReportView.as_view(), name="helpdesk-report"),
    *router.urls,
]
