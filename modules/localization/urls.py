# Mounted under /api/v1/ by omni/urls.py.
from django.urls import path

from .api import localization_context

urlpatterns = [path("localization/context", localization_context)]
