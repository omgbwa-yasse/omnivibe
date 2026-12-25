# Mounted under /api/v1/ by omni/urls.py (every loaded module's `urls` is included).
from .api.urls import urlpatterns

__all__ = ["urlpatterns"]
