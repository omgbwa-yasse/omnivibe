# Mounted under /api/v1/ by omni/urls.py.
from django.urls import path

from . import api

urlpatterns = [
    path("documents/letterhead", api.letterhead),
    path("documents/templates", api.templates),
    path("documents/templates/<slug:code>", api.template_detail),
    path("documents/templates/<slug:code>/preview", api.preview),
]
