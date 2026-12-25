# Mounted under /api/v1/ by omni/urls.py.
from django.urls import path, re_path

from . import api

U = r"[0-9a-f-]{36}"

urlpatterns = [
    path("fixed-assets/categories", api.categories),
    path("fixed-assets/categories/<int:pk>", api.category_detail),
    path("fixed-assets/assets", api.assets),
    path("fixed-assets/assets/<uuid:pk>", api.asset_detail),
    re_path(rf"^fixed-assets/assets/(?P<pk>{U})/(?P<action>in-service|dispose|scrap|revalue)$", api.asset_action),
    path("fixed-assets/depreciation", api.depreciation),
    path("fixed-assets/register", api.register),
    path("fixed-assets/inventories", api.inventories),
    path("fixed-assets/inventories/<uuid:pk>", api.inventory_detail),
    path("fixed-assets/inventories/<uuid:pk>/close", api.inventory_close),
    path("fixed-assets/counts/<uuid:pk>", api.count_detail),
]
