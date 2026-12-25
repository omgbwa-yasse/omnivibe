# Mounted under /api/v1/ by omni/urls.py.
from django.urls import path

from . import api

urlpatterns = [
    path("imports/importers", api.importers),
    path("imports/analyse", api.analyse),
    path("imports/jobs", api.jobs),
    path("imports/<int:pk>", api.detail),
    path("imports/<int:pk>/run", api.run),
]
