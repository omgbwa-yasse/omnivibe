from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter(trailing_slash=False)
router.register("field/interventions", views.InterventionViewSet, basename="field-intervention")
router.register("field/sites", views.SiteViewSet, basename="field-site")

urlpatterns = [
    path("field/references", views.ReferenceView.as_view(), name="field-references"),
    path("field/planning", views.PlanningView.as_view(), name="field-planning"),
    path("field/my-day", views.MyDayView.as_view(), name="field-my-day"),
    path("field/customer-sites", views.CustomerSitesView.as_view(), name="field-customer-sites"),
    path("field/technicians", views.TechnicianView.as_view(), name="field-technicians"),
    path("field/types", views.TypeView.as_view(), name="field-types"),
    path("field/reports/<str:code>", views.ReportView.as_view(), name="field-report"),
    *router.urls,
]
