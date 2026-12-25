from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter(trailing_slash=False)
router.register("shifts/rosters", views.RosterViewSet, basename="shifts-roster")
router.register("shifts/shifts", views.ShiftViewSet, basename="shifts-shift")
router.register("shifts/swaps", views.SwapViewSet, basename="shifts-swap")
for prefix, (model_cls, serializer) in views.REFERENCES.items():
    router.register(f"shifts/{prefix}", views._reference_viewset(model_cls, serializer), basename=f"shifts-{prefix}")

urlpatterns = [
    path("shifts/me", views.me, name="shifts-me"),
    path("shifts/me/ics", views.me_ics, name="shifts-me-ics"),
    path("shifts/colleagues", views.colleagues, name="shifts-colleagues"),
    path("shifts/reports/<str:name>", views.report, name="shifts-report"),
    path("shifts/config/defaults", views.install_defaults, name="shifts-config-defaults"),
]

urlpatterns += router.urls
