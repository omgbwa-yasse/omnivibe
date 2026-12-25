# Mounted under /api/v1/ by omni/urls.py.
from django.urls import path

from . import api

urlpatterns = [
    path("backups/jobs/<int:pk>", api.job_detail),
    path("backups/jobs/<int:pk>/confirm", api.confirm),
    path("backups/jobs/<int:pk>/files/<str:name>", api.download),
    path("backups/<slug:module>", api.app_backups),
    path("backups/<slug:module>/import", api.start_import),
]
