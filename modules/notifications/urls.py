# Mounted under /api/v1/ by omni/urls.py.
from rest_framework.routers import SimpleRouter

from .api import NotificationViewSet

router = SimpleRouter(trailing_slash=False)
router.register("notifications", NotificationViewSet, basename="notifications")

urlpatterns = router.urls
