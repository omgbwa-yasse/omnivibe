# Mounted under /api/v1/ by omni/urls.py.
from django.urls import path

from . import api

urlpatterns = [path("registry/modules/<slug:name>", api.module_detail)]
