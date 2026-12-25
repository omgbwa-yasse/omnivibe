from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter(trailing_slash=False)
router.register("legal/matters", views.MatterViewSet, basename="legal-matter")

urlpatterns = [
    path("legal/references", views.ReferenceView.as_view(), name="legal-references"),
    path("legal/references/<str:kind>", views.ReferenceSaveView.as_view(), name="legal-reference-save"),
    path("legal/due-date", views.DueDateView.as_view(), name="legal-due-date"),
    path("legal/agenda", views.AgendaView.as_view(), name="legal-agenda"),
    path("legal/reports/<str:code>", views.ReportView.as_view(), name="legal-report"),
    *router.urls,
]
