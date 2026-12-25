from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter(trailing_slash=False)
router.register("hr/employees", views.EmployeeViewSet, basename="hr-employee")
router.register("hr/contracts", views.ContractViewSet, basename="hr-contract")
router.register("hr/amendments", views.AmendmentViewSet, basename="hr-amendment")
router.register("hr/suspensions", views.SuspensionViewSet, basename="hr-suspension")
router.register("hr/movements", views.MovementViewSet, basename="hr-movement")
router.register("hr/assignments", views.AssignmentViewSet, basename="hr-assignment")
router.register("hr/exits", views.ExitViewSet, basename="hr-exit")
router.register("hr/documents", views.DocumentViewSet, basename="hr-document")
router.register("hr/checklist-items", views.ChecklistItemViewSet, basename="hr-checklist-item")
for prefix, model in views.REFERENCES.items():
    router.register(f"hr/config/{prefix}", views._reference_viewset(model), basename=f"hr-{prefix}")

urlpatterns = [
    path("hr/reports/<str:name>", views.report, name="hr-report"),
    path("hr/register", views.register, name="hr-register"),
    path("hr/export", views.export, name="hr-export"),
    path("hr/config/defaults", views.install_defaults, name="hr-defaults"),
    path("hr/config/scopes", views.scopes, name="hr-scopes"),
    *router.urls,
]
