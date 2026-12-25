# Mounted under /api/v1/ by omni/urls.py.
from django.urls import path

from . import api

urlpatterns = [
    path("studio/modules", api.modules),
    path("studio/modules/<slug:code>", api.module_detail),
    path("studio/modules/<slug:code>/objects", api.save_object),
    path("studio/modules/<slug:code>/objects/<slug:obj>/fields", api.save_field),
    path("studio/modules/<slug:code>/objects/<slug:obj>/rules", api.save_rule),
    path("studio/modules/<slug:code>/objects/<slug:obj>/records", api.records),
    path("studio/modules/<slug:code>/package", api.package),
    path("studio/modules/<slug:code>/duplicate", api.duplicate),
    path("studio/records/<int:pk>", api.record_detail),
    path("studio/packages/<int:pk>", api.package_download),
    path("studio/packages/<int:pk>/action", api.package_action),
    path("studio/marketplace", api.marketplace),
    path("studio/install", api.install),
]
