# Mounted under /api/v1/ by omni/urls.py.
from django.urls import path, re_path

from . import api

urlpatterns = [
    path("tax/taxes", api.taxes),
    path("tax/taxes/<uuid:pk>", api.tax_detail),
    path("tax/taxes/<uuid:pk>/rates", api.tax_rates),
    re_path(r"^tax/taxes/(?P<pk>[0-9a-f-]{36})/(?P<action>archive|restore)$", api.tax_action),
    path("tax/groups", api.groups),
    path("tax/groups/<uuid:pk>", api.group_detail),
    path("tax/regimes", api.regimes),
    path("tax/install", api.install),
    path("tax/compute", api.compute),
]
