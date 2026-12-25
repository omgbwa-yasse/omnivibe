from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter(trailing_slash=False)
router.register("maintenance/references", views.ReferenceViewSet, basename="maintenance-reference")
router.register("maintenance/sites", views.SiteViewSet, basename="maintenance-site")
router.register("maintenance/spare-parts", views.SparePartViewSet, basename="maintenance-part")
router.register("maintenance/task-lists", views.TaskListViewSet, basename="maintenance-task-list")
router.register("maintenance/equipment", views.EquipmentViewSet, basename="maintenance-equipment")
router.register("maintenance/requests", views.RequestViewSet, basename="maintenance-request")
router.register("maintenance/work-orders", views.WorkOrderViewSet, basename="maintenance-work-order")
router.register("maintenance/plans", views.PlanViewSet, basename="maintenance-plan")

urlpatterns = [
    path("maintenance/reports/<str:code>", views.ReportView.as_view(), name="maintenance-report"),
    *router.urls,
]
