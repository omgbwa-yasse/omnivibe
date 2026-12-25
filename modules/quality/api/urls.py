from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter(trailing_slash=False)
router.register("quality/nonconformities", views.NonConformityViewSet, basename="quality-nc")
router.register("quality/actions", views.ActionViewSet, basename="quality-action")
router.register("quality/processes", views.ProcessViewSet, basename="quality-process")
router.register("quality/objectives", views.ObjectiveViewSet, basename="quality-objective")
router.register("quality/reviews", views.ReviewViewSet, basename="quality-review")

urlpatterns = [
    path("quality/references", views.ReferenceView.as_view(), name="quality-references"),
    path("quality/reports/<str:code>", views.ReportView.as_view(), name="quality-report"),
    *router.urls,
]
